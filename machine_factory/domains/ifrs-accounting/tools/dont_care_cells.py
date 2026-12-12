#!/usr/bin/env python3
"""Regenerate the IFRS native machines' unasserted cells as don't cares.

Each IFRS machine has one CES per assertion cell. The asserted cell is a letter
(`{"value": 0.5|1.0, "comparatorType": "equals"}`); every other cell was written
`{"value": 0.0, "comparatorType": "gte"}` to mean "any value". Under binarized
gte that cell matches only an "off" input (RealityEngine_CI#606), so both
assertions at once matched nothing (RealityEngine_Machines#503 fixture #3).

The owner ruled on 2026-12-12 that a don't care is the element
`{"value": -1}`: not a member of the input alphabet, accepted for any value
before any comparator (RealityEngine_CI SURFACE_SPEC.md, "A machine's
alphabets" and "Comparators"). This tool writes every unasserted cell that way.
It changes nothing else, and it is idempotent.

  --write   rewrite machines/domains/ifrs-accounting/*.json
  --check   exit 1 if any machine still holds a {0.0, gte} stand-in
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MACHINES = ROOT / "machines" / "domains" / "ifrs-accounting"
STAND_IN = {"value": 0.0, "comparatorType": "gte"}
DONT_CARE = {"value": -1}


def is_stand_in(element: dict) -> bool:
    return element == STAND_IN


def regenerate(doc: dict) -> int:
    changed = 0
    for sequence in doc["machine"]["sequences"]:
        for event in sequence["events"]:
            elements = event["elements"]
            for i, element in enumerate(elements):
                if is_stand_in(element):
                    elements[i] = dict(DONT_CARE)
                    changed += 1
            asserted = [e for e in elements if e != DONT_CARE]
            if len(asserted) != 1 or asserted[0].get("comparatorType") != "equals":
                raise SystemExit(f"{doc['machine']['name']}: {sequence['id']} does not assert exactly one equals cell")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    files = sorted(MACHINES.glob("*.json"))
    total = stale = 0
    for path in files:
        raw = path.read_text()
        doc = json.loads(raw)
        n = regenerate(doc)
        total += n
        if n:
            stale += 1
            if args.write:
                path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    if args.check:
        if stale:
            print(f"dont_care_cells: {stale} of {len(files)} IFRS machines still hold {total} {{0.0, gte}} stand-ins; run --write")
            return 1
        print(f"dont_care_cells: OK ({len(files)} IFRS machines, no stand-ins)")
        return 0
    print(f"dont_care_cells: wrote {total} don't-care cells in {stale} of {len(files)} IFRS machines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
