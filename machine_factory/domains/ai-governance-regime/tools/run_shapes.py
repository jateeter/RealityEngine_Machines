#!/usr/bin/env python3
"""Run the release shapes over the contract fixtures (needs rdflib + pyshacl).

    python3 tools/run_shapes.py
Prints one JSON line: {file: conforms}. tools/verify_contracts.py runs it with
the interpreter named by RE_SHACL_PYTHON, or this one if it has pyshacl.
"""
import json
import sys
from pathlib import Path

import pyshacl
import rdflib

PKG = Path(__file__).resolve().parent.parent
shapes = rdflib.Graph().parse(PKG / "releases" / "v0.0.3" / "governance-asset-shapes.ttl", format="turtle")
fx = PKG / "acceptance" / "contract-fixtures"
out = {}
for f in sorted(p.name for p in fx.glob("*.json") if p.name != "index.json"):
    data = rdflib.Graph().parse(data=(fx / f).read_text(), format="json-ld")
    conforms, _, _ = pyshacl.validate(data, shacl_graph=shapes, advanced=True)
    out[f] = bool(conforms)
json.dump(out, sys.stdout)
print()
