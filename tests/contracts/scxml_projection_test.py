#!/usr/bin/env python3
"""Contract tests for W3C SCXML 1.0 corpus projection (RealityEngine_Machines#117).

Verifies:
1. `scripts/generate-scxml.py --check` passes with zero drift across the full
   corpus and manifest.
2. Every generated `.scxml` document conforms to W3C SCXML 1.0 structural rules:
   valid XML in the `http://www.w3.org/2005/07/scxml` namespace, `version="1.0"`,
   unique state IDs, valid `initial` attributes, valid `<transition target>`
   targets within the same region, and zero unreachable states.
3. Chomsky-level-3 language equivalence: running both the CES machine simulator
   and an independent W3C SCXML interpreter on every machine's declared
   `inputSequences` produces identical emitted output-event streams.
"""

from __future__ import annotations

import importlib.util
import json
import unittest
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "generate-scxml.py"
SCXML_ROOT = REPO_ROOT / "semantics" / "scxml"
MANIFEST = REPO_ROOT / "semantics" / "scxml-manifest.json"
SCXML_NS = "http://www.w3.org/2005/07/scxml"


def _load_projector():
    spec = importlib.util.spec_from_file_location("generate_scxml", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _validate_scxml_document(path: Path) -> list[str]:
    """Validate W3C SCXML 1.0 structural and reachability invariants."""
    errors: list[str] = []
    tag_ns = f"{{{SCXML_NS}}}"
    try:
        root = ET.fromstring(path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        return [f"{path}: invalid XML: {exc}"]

    if root.tag != f"{tag_ns}scxml":
        errors.append(f"{path}: root tag is {root.tag}, expected {tag_ns}scxml")
    if root.attrib.get("version") != "1.0":
        errors.append(f"{path}: version must be 1.0")

    # Collect all IDs for document-wide uniqueness check.
    all_ids: list[str] = []
    for elem in root.iter():
        eid = elem.attrib.get("id")
        if eid is not None:
            all_ids.append(eid)
    if len(all_ids) != len(set(all_ids)):
        errors.append(f"{path}: duplicate id attribute(s) in SCXML document")

    # Validate top-level initial attribute targets a direct child.
    top_init = root.attrib.get("initial")
    direct_child_ids = {child.attrib.get("id") for child in root if child.attrib.get("id")}
    if top_init not in direct_child_ids:
        errors.append(f"{path}: scxml initial={top_init!r} does not target a direct child")

    parallel = root.find(f"{tag_ns}parallel")
    regions = list(parallel.findall(f"{tag_ns}state")) if parallel is not None else list(root.findall(f"{tag_ns}state"))

    for rnode in regions:
        rid = rnode.attrib.get("id")
        rinit = rnode.attrib.get("initial")
        states = {s.attrib["id"]: s for s in rnode.findall(f"{tag_ns}state")}
        if rinit not in states:
            errors.append(f"{path}: region {rid} initial={rinit!r} missing from child states")
            continue

        # Check all transitions resolve within the region and compute reachability.
        adj: dict[str, set[str]] = {sid: set() for sid in states}
        for sid, snode in states.items():
            for tnode in snode.findall(f"{tag_ns}transition"):
                target = tnode.attrib.get("target")
                if target not in states:
                    errors.append(f"{path}: region {rid} state {sid} dangling target={target!r}")
                else:
                    adj[sid].add(target)

        seen: set[str] = {rinit}
        q: deque[str] = deque([rinit])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        unreachable = sorted(set(states) - seen)
        if unreachable:
            errors.append(f"{path}: region {rid} has unreachable state(s): {unreachable}")

    return errors


class ScxmlProjectionTests(unittest.TestCase):
    def test_scxml_drift_gate_and_determinism(self) -> None:
        mod = _load_projector()
        rc = mod.run("check", domain_filter=None, validate_equiv=False)
        self.assertEqual(rc, 0, "SCXML projections or manifest drifted from corpus")

    def test_every_generated_scxml_is_valid_w3c_scxml_with_full_reachability(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertGreater(manifest["machineCount"], 1000)
        errors: list[str] = []
        for entry in manifest["machines"].values():
            scxml_path = REPO_ROOT / entry["scxmlPath"]
            errors.extend(_validate_scxml_document(scxml_path))
        self.assertEqual(errors, [], "\n".join(errors[:20]))

    def test_ces_and_scxml_recogniser_language_equivalence(self) -> None:
        mod = _load_projector()
        rc = mod.run("check", domain_filter=None, validate_equiv=True)
        self.assertEqual(rc, 0, "CES vs SCXML output-stream language equivalence failed")


if __name__ == "__main__":
    unittest.main()
