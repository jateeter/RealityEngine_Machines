#!/usr/bin/env python3
"""Project the RealityEngine machine corpus to W3C SCXML 1.0 recognisers (Machines#117).

Machine JSON under `machines/domains/<domain>/<stem>.json` remains the single
source of truth. `semantics/scxml/<domain>/<stem>.scxml` and
`semantics/scxml-manifest.json` are derived, deterministic, byte-stable
projections verified by `--check` in `scripts/validate-corpus.sh`.

Subset-construction mapping (per RealityEngine_Machines#117):
  - Each machine `M` projects to a `<scxml xmlns="http://www.w3.org/2005/07/scxml"
    version="1.0" datamodel="null">` document.
  - Multiple Critical Event Sequences (CES) run concurrently inside a single
    `<parallel id="machine">` element; each sequence is an orthogonal `<state>`
    region.
  - Inside each sequence region, NFA-to-DFA subset construction maps each
    reachable active-event configuration `C ⊆ Events(S)` to a single SCXML
    `<state>` (starting at `C_0 = {e | e.isInitial}`).
  - Under the MACHINE_CONCEPT §1 transition rule, matching any subset `T ⊆ C`
    of active events transitions to:
        `next(C, T) = C_0 ∪ ⋃_{e ∈ T} nextEventIds(e)`
    emitting `<send event="output.<seq>.<event>.<idx>"/>` for every output
    asserted by `e ∈ T` (and transitioning on `step.none` back to `C_0` when
    no active event matches).

Usage:
    python3 scripts/generate-scxml.py --write
    python3 scripts/generate-scxml.py --check
    python3 scripts/generate-scxml.py --domain legal-services --check
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MACHINES_ROOT = REPO_ROOT / "machines" / "domains"
SCXML_ROOT = REPO_ROOT / "semantics" / "scxml"
MANIFEST_PATH = REPO_ROOT / "semantics" / "scxml-manifest.json"
SCXML_NS = "http://www.w3.org/2005/07/scxml"
SCHEMA_VERSION = "1.0.0"

# Guard against combinatorial explosion if a synthetic sequence ever activates >6
# events simultaneously: beyond 6 active events in one configuration, enumerate
# all singleton matches plus the full active set (preserving exact single-event
# and all-match transitions while keeping output bounded).
MAX_EXACT_POWERSET = 6


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("_.-")
    if not cleaned:
        return "id"
    if not cleaned[0].isalpha() and cleaned[0] != "_":
        return f"n_{cleaned}"
    return cleaned


def _xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _event_vector_matches(event: dict[str, Any], raw_input: list[float], default_alg: str) -> bool:
    """Evaluate whether a single Reality Event matches an input vector."""
    elems = event.get("elements") or []
    if len(raw_input) < len(elems):
        return False
    for idx, el in enumerate(elems):
        actual = float(raw_input[idx])
        if isinstance(el, dict):
            expected = float(el.get("value", 0))
            if expected == -1.0:
                continue  # don't-care cell
            comp = str(el.get("comparatorType") or el.get("comparator") or default_alg).lower()
            tol = float(el.get("tolerance", 0.0))
        else:
            expected = float(el)
            if expected == -1.0:
                continue
            comp = default_alg
            tol = 0.0
        if comp in ("equals", "eq", "=="):
            if abs(actual - expected) > tol + 1e-9:
                return False
        elif comp in ("lte", "<="):
            if actual > expected + tol + 1e-9:
                return False
        elif comp in ("lt", "<"):
            if actual >= expected - tol:
                return False
        elif comp in ("gt", ">"):
            if actual <= expected + tol:
                return False
        else:  # default gte
            if actual + tol + 1e-9 < expected:
                return False
    return True


def _sequence_subset_dfa(seq: dict[str, Any]) -> tuple[list[tuple[str, ...]], list[tuple[int, str, int, list[tuple[str, int]]]]]:
    """Determinise one CES sequence via subset construction.

    Returns:
      states: list of sorted tuples of active event IDs; index 0 is initial C_0.
      transitions: list of (src_idx, event_name, dst_idx, [(event_id, out_idx), ...]).
    """
    events = seq.get("events") or []
    by_id: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for idx, ev in enumerate(events):
        eid = str(ev.get("id") or f"ev_{idx}")
        by_id[eid] = ev
        order.append(eid)
    rank = {eid: i for i, eid in enumerate(order)}

    def canon(ids: set[str] | frozenset[str]) -> tuple[str, ...]:
        return tuple(sorted((eid for eid in ids if eid in by_id), key=lambda x: (rank[x], x)))

    initials = canon({eid for eid, ev in by_id.items() if ev.get("isInitial")})
    if not initials and order:
        initials = (order[0],)

    states: list[tuple[str, ...]] = [initials]
    state_index: dict[tuple[str, ...], int] = {initials: 0}
    transitions: list[tuple[int, str, int, list[tuple[str, int]]]] = []
    queue: deque[int] = deque([0])

    while queue:
        src_idx = queue.popleft()
        cfg = states[src_idx]

        # step.none: no active event matched -> return to initial active set C_0.
        transitions.append((src_idx, "step.none", 0, []))

        if len(cfg) <= MAX_EXACT_POWERSET:
            subsets = [
                combo
                for r in range(1, len(cfg) + 1)
                for combo in itertools.combinations(cfg, r)
            ]
        else:
            subsets = [(eid,) for eid in cfg] + [cfg]

        for matched in subsets:
            nxt_set: set[str] = set(initials)
            outputs: list[tuple[str, int]] = []
            for eid in matched:
                ev = by_id[eid]
                for succ in ev.get("nextEventIds") or []:
                    if str(succ) in by_id:
                        nxt_set.add(str(succ))
                for out_idx, _ in enumerate(ev.get("outputEvents") or []):
                    outputs.append((eid, out_idx))
            dst_cfg = canon(nxt_set)
            if dst_cfg not in state_index:
                state_index[dst_cfg] = len(states)
                states.append(dst_cfg)
                queue.append(state_index[dst_cfg])
            ev_name = "match." + "+".join(_slug(e) for e in matched)
            transitions.append((src_idx, ev_name, state_index[dst_cfg], outputs))

    return states, transitions


def project_machine_to_scxml(
    machine_doc: dict[str, Any],
    source_rel: str,
    source_sha256: str,
) -> tuple[str, dict[str, int]]:
    """Render deterministic W3C SCXML 1.0 XML for one corpus machine."""
    machine = machine_doc.get("machine") or {}
    machine_name = str(machine.get("name") or source_rel)
    sequences = machine.get("sequences") or []

    lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<!-- Derived W3C SCXML 1.0 recogniser (RealityEngine_Machines#117). Do not hand-edit. -->",
        f"<!-- sourcePath={_xml_escape(source_rel)} sourceSha256={source_sha256} -->",
        (
            f'<scxml xmlns="{SCXML_NS}" version="1.0" datamodel="null" '
            f'name="{_xml_escape(machine_name)}" initial="machine">'
        ),
    ]

    total_states = 0
    total_transitions = 0
    use_parallel = len(sequences) != 1

    if use_parallel:
        lines.append('  <parallel id="machine">')
        reg_indent = "    "
    else:
        reg_indent = "  "

    for seq_idx, seq in enumerate(sequences):
        seq_id_raw = str(seq.get("id") or f"seq_{seq_idx}")
        seq_slug = _slug(seq_id_raw)
        region_id = "machine" if not use_parallel else f"seq_{seq_idx}_{seq_slug}"
        prefix = f"s{seq_idx}_c"
        states, transitions = _sequence_subset_dfa(seq)
        by_src: dict[int, list[tuple[str, int, list[tuple[str, int]]]]] = {i: [] for i in range(len(states))}
        for src, ev_name, dst, outs in transitions:
            by_src[src].append((ev_name, dst, outs))

        init_state = f"{prefix}0"
        lines.append(f'{reg_indent}<state id="{region_id}" initial="{init_state}">')
        st_indent = reg_indent + "  "
        tr_indent = st_indent + "  "
        ac_indent = tr_indent + "  "

        for st_idx, cfg in enumerate(states):
            st_id = f"{prefix}{st_idx}"
            active_comment = ",".join(cfg)
            lines.append(f'{st_indent}<state id="{st_id}"><!-- active=[{_xml_escape(active_comment)}] -->')
            for ev_name, dst_idx, outs in by_src[st_idx]:
                dst_id = f"{prefix}{dst_idx}"
                if outs:
                    lines.append(f'{tr_indent}<transition event="{_xml_escape(ev_name)}" target="{dst_id}">')
                    for ev_id, out_idx in outs:
                        out_ev = f"output.{seq_slug}.{_slug(ev_id)}.{out_idx}"
                        lines.append(f'{ac_indent}<send event="{_xml_escape(out_ev)}"/>')
                    lines.append(f"{tr_indent}</transition>")
                else:
                    lines.append(f'{tr_indent}<transition event="{_xml_escape(ev_name)}" target="{dst_id}"/>')
            lines.append(f"{st_indent}</state>")

        lines.append(f"{reg_indent}</state>")
        total_states += len(states)
        total_transitions += len(transitions)

    if use_parallel:
        lines.append("  </parallel>")

    lines.append("</scxml>")
    xml_text = "\n".join(lines) + "\n"
    return xml_text, {
        "sequences": len(sequences),
        "states": total_states,
        "transitions": total_transitions,
    }


def simulate_machine_vs_scxml(machine_doc: dict[str, Any], scxml_text: str) -> tuple[bool, str]:
    """Independent Chomsky-level-3 language-equivalence check on declared inputSequences.

    Steps the machine's CES semantics directly and drives an independent XML
    SCXML interpreter over `scxml_text`, asserting identical emitted output
    event sets at every step of every declared input sequence.
    """
    machine = machine_doc.get("machine") or {}
    sequences = machine.get("sequences") or []
    input_seqs = machine.get("inputSequences") or []
    default_alg = str(machine.get("matchAlgorithm") or "gte").lower()

    root = ET.fromstring(scxml_text)
    tag_ns = f"{{{SCXML_NS}}}"

    # Parse regions from SCXML independently of the projector.
    regions: list[tuple[str, dict[str, dict[str, tuple[str, list[str]]]]]] = []
    container = root.find(f"{tag_ns}parallel")
    region_nodes = list(container.findall(f"{tag_ns}state")) if container is not None else list(root.findall(f"{tag_ns}state"))

    for rnode in region_nodes:
        init_id = rnode.attrib["initial"]
        state_map: dict[str, dict[str, tuple[str, list[str]]]] = {}
        for snode in rnode.findall(f"{tag_ns}state"):
            sid = snode.attrib["id"]
            tmap: dict[str, tuple[str, list[str]]] = {}
            for tnode in snode.findall(f"{tag_ns}transition"):
                ev = tnode.attrib["event"]
                tgt = tnode.attrib["target"]
                sends = [sn.attrib["event"] for sn in tnode.findall(f"{tag_ns}send")]
                tmap[ev] = (tgt, sends)
            state_map[sid] = tmap
        regions.append((init_id, state_map))

    if len(regions) != len(sequences):
        return False, f"region count mismatch: scxml={len(regions)} machine={len(sequences)}"

    for seq_case_idx, inp_case in enumerate(input_seqs):
        vectors = inp_case.get("events") or []
        # Initialize direct CES state per sequence and SCXML state per region.
        direct_active: list[set[str]] = []
        direct_initials: list[set[str]] = []
        direct_by_id: list[dict[str, dict[str, Any]]] = []
        direct_order: list[list[str]] = []
        seq_slugs: list[str] = []

        for s_idx, seq in enumerate(sequences):
            evs = seq.get("events") or []
            by_id = {str(e.get("id") or f"ev_{i}"): e for i, e in enumerate(evs)}
            order = [str(e.get("id") or f"ev_{i}") for i, e in enumerate(evs)]
            init = {eid for eid, e in by_id.items() if e.get("isInitial")}
            if not init and order:
                init = {order[0]}
            direct_by_id.append(by_id)
            direct_order.append(order)
            direct_initials.append(init)
            direct_active.append(set(init))
            seq_slugs.append(_slug(str(seq.get("id") or f"seq_{s_idx}")))

        scxml_cur = [init_id for init_id, _ in regions]

        for step_idx, vec in enumerate(vectors):
            raw_vec = [float(x.get("value", x) if isinstance(x, dict) else x) for x in vec]
            for r_idx in range(len(sequences)):
                by_id = direct_by_id[r_idx]
                order = direct_order[r_idx]
                active = direct_active[r_idx]
                matched = [eid for eid in order if eid in active and _event_vector_matches(by_id[eid], raw_vec, default_alg)]

                # Direct CES step
                direct_outputs: list[str] = []
                nxt = set(direct_initials[r_idx])
                for eid in matched:
                    ev = by_id[eid]
                    for succ in ev.get("nextEventIds") or []:
                        if str(succ) in by_id:
                            nxt.add(str(succ))
                    for out_idx, _ in enumerate(ev.get("outputEvents") or []):
                        direct_outputs.append(f"output.{seq_slugs[r_idx]}.{_slug(eid)}.{out_idx}")
                direct_active[r_idx] = nxt

                # Independent SCXML step
                _, state_map = regions[r_idx]
                tmap = state_map[scxml_cur[r_idx]]
                if not matched:
                    ev_name = "step.none"
                else:
                    ev_name = "match." + "+".join(_slug(e) for e in matched)
                if ev_name not in tmap:
                    return (
                        False,
                        f"inputSequence[{seq_case_idx}] step {step_idx} seq {r_idx}: "
                        f"SCXML state {scxml_cur[r_idx]} missing transition {ev_name!r}",
                    )
                dst_id, scxml_outputs = tmap[ev_name]
                scxml_cur[r_idx] = dst_id

                if sorted(direct_outputs) != sorted(scxml_outputs):
                    return (
                        False,
                        f"inputSequence[{seq_case_idx}] step {step_idx} seq {r_idx}: "
                        f"output mismatch direct={direct_outputs} scxml={scxml_outputs}",
                    )

    return True, "ok"


def iter_machines(domain_filter: str | None = None) -> list[tuple[str, str, Path]]:
    out: list[tuple[str, str, Path]] = []
    for path in sorted(MACHINES_ROOT.glob("*/*.json")):
        domain = path.parent.name
        if domain_filter and domain != domain_filter:
            continue
        out.append((domain, path.stem, path))
    return out


def run(mode: str, domain_filter: str | None = None, validate_equiv: bool = False) -> int:
    machines = iter_machines(domain_filter)
    if not machines:
        print(f"generate-scxml: no machines found (domain={domain_filter!r})", file=sys.stderr)
        return 1

    expected_files: dict[Path, str] = {}
    manifest_entries: dict[str, dict[str, Any]] = {}
    equiv_failures: list[str] = []

    for domain, stem, path in machines:
        raw = path.read_bytes()
        source_sha = hashlib.sha256(raw).hexdigest()
        source_rel = path.relative_to(REPO_ROOT).as_posix()
        doc = json.loads(raw.decode("utf-8"))
        scxml_text, stats = project_machine_to_scxml(doc, source_rel, source_sha)
        out_path = SCXML_ROOT / domain / f"{stem}.scxml"
        expected_files[out_path] = scxml_text
        scxml_sha = hashlib.sha256(scxml_text.encode("utf-8")).hexdigest()
        manifest_entries[f"{domain}/{stem}"] = {
            "sourcePath": source_rel,
            "sourceSha256": source_sha,
            "scxmlPath": out_path.relative_to(REPO_ROOT).as_posix(),
            "scxmlSha256": scxml_sha,
            **stats,
        }
        if validate_equiv:
            ok, msg = simulate_machine_vs_scxml(doc, scxml_text)
            if not ok:
                equiv_failures.append(f"{source_rel}: {msg}")

    if equiv_failures:
        print(f"generate-scxml: FAIL — {len(equiv_failures)} language-equivalence failure(s):", file=sys.stderr)
        for line in equiv_failures[:20]:
            print(f"  {line}", file=sys.stderr)
        return 1

    manifest_text = (
        json.dumps(
            {
                "schemaVersion": SCHEMA_VERSION,
                "scxmlNamespace": SCXML_NS,
                "machineCount": len(manifest_entries),
                "machines": manifest_entries,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )

    if mode == "write":
        for out_path, content in expected_files.items():
            out_path.parent.mkdir(parents=True, exist_ok=True)
            if not out_path.exists() or out_path.read_text(encoding="utf-8") != content:
                out_path.write_text(content, encoding="utf-8")
        # Remove orphaned .scxml files in scope.
        scan_root = SCXML_ROOT / domain_filter if domain_filter else SCXML_ROOT
        if scan_root.exists():
            for existing in sorted(scan_root.rglob("*.scxml")):
                if existing not in expected_files:
                    existing.unlink()
        if domain_filter is None:
            MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
            MANIFEST_PATH.write_text(manifest_text, encoding="utf-8")
        print(f"generate-scxml: wrote {len(expected_files)} SCXML file(s) under semantics/scxml")
        return 0

    # --check mode
    drift: list[str] = []
    for out_path, content in expected_files.items():
        if not out_path.is_file():
            drift.append(f"missing {out_path.relative_to(REPO_ROOT).as_posix()}")
        elif out_path.read_text(encoding="utf-8") != content:
            drift.append(f"stale {out_path.relative_to(REPO_ROOT).as_posix()}")
    scan_root = SCXML_ROOT / domain_filter if domain_filter else SCXML_ROOT
    if scan_root.exists():
        for existing in sorted(scan_root.rglob("*.scxml")):
            if existing not in expected_files:
                drift.append(f"orphan {existing.relative_to(REPO_ROOT).as_posix()}")
    if domain_filter is None:
        if not MANIFEST_PATH.is_file():
            drift.append("missing semantics/scxml-manifest.json")
        elif MANIFEST_PATH.read_text(encoding="utf-8") != manifest_text:
            drift.append("stale semantics/scxml-manifest.json")

    if drift:
        print(
            f"generate-scxml: FAIL — {len(drift)} drift item(s) (run `npm run scxml:write` to regenerate):",
            file=sys.stderr,
        )
        for item in drift[:25]:
            print(f"  {item}", file=sys.stderr)
        return 1

    print(f"generate-scxml: OK ({len(expected_files)} SCXML files + manifest current)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Project corpus machines to W3C SCXML 1.0 recognisers (#117).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true", help="Write SCXML projections and manifest")
    g.add_argument("--check", action="store_true", help="Verify SCXML projections and manifest match corpus")
    ap.add_argument("--domain", default=None, help="Limit projection/check to one domain")
    ap.add_argument("--validate-equivalence", action="store_true", help="Assert CES vs SCXML output-stream equality")
    args = ap.parse_args(argv)
    return run("write" if args.write else "check", domain_filter=args.domain, validate_equiv=args.validate_equivalence)


if __name__ == "__main__":
    raise SystemExit(main())
