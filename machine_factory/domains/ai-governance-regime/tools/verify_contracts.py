#!/usr/bin/env python3
"""Verify the ai-governance-regime document contracts, offline.

    python3 tools/verify_contracts.py
    RE_SHACL_PYTHON=/path/to/python-with-pyshacl python3 tools/verify_contracts.py

  * build     - schemas, release shapes, templates and fixtures are
                byte-identical to tools/build_contracts.py output;
  * schema    - every schema compiles under Ajv draft 2020-12 in strict mode
                (tools/validate_contracts.mjs); every valid fixture passes;
                every invalid fixture marked `schema` or `both` fails;
  * shapes    - the release shapes run over the fixtures (tools/run_shapes.py,
                pyshacl): valid fixtures conform, invalid ones marked
                `shacl` or `both` do not. SKIPPED, and said so, when no
                interpreter with pyshacl is available;
  * baseline  - every V0.18 citation the shapes carry over occurs in both
                V0.18 and V0.19 (releases/v0.0.3/baseline-verification.json);
  * release   - the shapes use the unversioned namespace and carry the
                release and contract version as fields (GOV-SD-25);
  * templates - every template is version 0.1 and names its schema.

The fixtures are synthetic: their hashes and signatures verify nothing.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
REPO = PKG.parents[2]


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, PKG / "tools" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def shacl_python() -> str | None:
    env = os.environ.get("RE_SHACL_PYTHON")
    if env:
        return env
    if importlib.util.find_spec("pyshacl") and importlib.util.find_spec("rdflib"):
        return sys.executable
    return None


def main() -> int:
    errors: list[str] = []
    fail = errors.append
    B = load("build_contracts")
    C = B.C

    out = B.outputs()
    stale = sorted(str(p.relative_to(PKG)) for p, text in out.items() if not p.exists() or p.read_text() != text)
    if stale:
        fail("build: not reproducible from tools/build_contracts.py: " + ", ".join(stale))
    generated = {p.resolve() for p in out}
    for p in sorted(B.FIXTURES.glob("*")):
        if p.resolve() not in generated:
            fail(f"build: {p.relative_to(PKG)} is not generated")

    index = json.loads((B.FIXTURES / "index.json").read_text())
    layer = {e["file"]: e["rejectedBy"] for e in index["invalid"]}

    node = shutil.which("node")
    if not node:
        fail("schema: node is not on PATH")
    else:
        r = subprocess.run([node, str(PKG / "tools" / "validate_contracts.mjs"), str(REPO)], capture_output=True, text=True)
        if r.returncode != 0:
            fail("schema: " + (r.stderr.strip().splitlines() or ["validate_contracts.mjs failed"])[-1])
        else:
            res = json.loads(r.stdout)
            before = len(errors)
            if res["compiled"] != len(C.TYPES) + 1:
                fail(f"schema: {res['compiled']} schemas compiled, expected {len(C.TYPES) + 1}")
            for f, errs in res["valid"].items():
                if errs:
                    fail(f"schema: valid fixture {f} fails: {errs[:3]}")
            for f, rejected in res["invalid"].items():
                if rejected != (layer[f] in ("schema", "both")):
                    fail(f"schema: {f} is {'rejected' if rejected else 'accepted'}; expected {layer[f]}")
            print(f"schema: {res['compiled']} compiled; {len(res['valid'])} valid fixtures pass; {len(res['invalid'])} invalid fixtures as expected" if len(errors) == before else "schema: failures below")

    py = shacl_python()
    if not py:
        print("shapes: SKIPPED - no interpreter with pyshacl (set RE_SHACL_PYTHON); the release shapes were not run")
    else:
        r = subprocess.run([py, str(PKG / "tools" / "run_shapes.py")], capture_output=True, text=True)
        if r.returncode != 0:
            fail("shapes: " + (r.stderr.strip().splitlines() or ["run_shapes.py failed"])[-1])
        else:
            res = json.loads(r.stdout)
            n_bad = 0
            for f, conforms in res.items():
                want_violation = layer.get(f) in ("shacl", "both")
                if f.endswith(".valid.json") and not conforms:
                    fail(f"shapes: valid fixture {f} violates the release shapes"); n_bad += 1
                elif f.endswith(".invalid.json") and conforms == want_violation:
                    fail(f"shapes: {f} {'conforms' if conforms else 'violates'}; expected {layer[f]}"); n_bad += 1
            print(f"shapes: {len(res) - n_bad} / {len(res)} fixtures as expected")

    v018 = (PKG / "intake" / "BASELINE-V0.18-NIST.md").read_text()
    v019 = (PKG / "intake" / "BASELINE-V0.19-NIST.md").read_text()
    ver = json.loads(B.VERIFICATION.read_text())
    checked = 0
    for item in ver["items"]:
        if item["check"]:
            checked += 1
            for name, text in (("V0.18", v018), ("V0.19", v019)):
                if item["check"] not in text:
                    fail(f"baseline: {item['v018']!r} not found in {name}")
    print(f"baseline: {checked} citations found in V0.18 and V0.19; {len(ver['items']) - checked} non-citation items recorded")

    ttl = B.SHAPES.read_text()
    if f"@prefix re:   <{C.NS}> ." not in ttl or "/v0.18#" in ttl:
        fail("release: the shapes do not use the unversioned namespace")
    if f'owl:versionInfo "{C.VERSION}"' not in ttl or f're:release "{C.RELEASE}"' not in ttl:
        fail("release: the shapes do not carry their version and release as fields")

    for key in C.TYPES:
        text = (PKG / "templates" / f"{B.SLUGS[key]}.md").read_text()
        if f'templateVersion: "{C.TEMPLATE_VERSION}"' not in text or f"schema: {C.SCHEMA_ID_BASE}{B.SLUGS[key]}.schema.json" not in text:
            fail(f"templates: {B.SLUGS[key]}.md is not version {C.TEMPLATE_VERSION} or does not name its schema")

    for e in errors:
        print("FAIL: " + e)
    print("PASS" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
