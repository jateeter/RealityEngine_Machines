#!/usr/bin/env python3
"""Each corpus machine's notification cell (RealityEngine_CI SURFACE_SPEC
"Re-deployment"; RealityEngine_CI#972).

Every machine reserves one ISRE element, its notification cell, in the
`mutation-notification` band of domains/domain-registry.json. The engines add
the machine's `mutation-bus` edge (role `notification`) and its clearer CES,
R = a -> !a, when they load it (owner, 2026-12-04): nothing is written into a
machine file, so declared forms and the corpus fingerprint do not move. The
engines read the cell from domains/mutation-bus-allocation.json, which this
script keeps, keyed by machine name and append-only: a cell is never
reassigned, and a machine added later takes the next free one.

A machine whose file declares its own notification edge is left to it.

  --write   allocate a cell to every machine that has none
  --check   fail when a machine has no cell, a cell is held twice, or one lies
            outside the band (the default)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MACHINES = REPO / "machines"
REGISTRY = REPO / "domains" / "domain-registry.json"
ALLOCATION = REPO / "domains" / "mutation-bus-allocation.json"
BAND_ID = "mutation-notification"


def band() -> tuple[int, int]:
    for r in json.loads(REGISTRY.read_text())["rangePolicy"]["reservedRanges"]:
        if r.get("id") == BAND_ID:
            return int(r["offset"]), int(r["length"])
    raise SystemExit(f"{REGISTRY}: no reservedRange {BAND_ID}")


def declares_own(m: dict) -> bool:
    return any(isinstance(ic, dict) and ic.get("type") == "mutation-bus" and ic.get("role") == "notification"
               for ic in (m.get("metadata") or {}).get("interconnections") or [])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    offset, length = band()
    alloc = json.loads(ALLOCATION.read_text()) if ALLOCATION.exists() else {
        "schemaVersion": "1.0.0",
        "purpose": "Each machine's notification cell, read by the engines at load (SURFACE_SPEC 'Re-deployment'). "
                   "Append-only: a cell is never reassigned. Written by scripts/allocate-mutation-cells.py --write.",
        "band": {"id": BAND_ID, "offset": offset, "length": length},
        "cells": {}}
    alloc["band"] = {"id": BAND_ID, "offset": offset, "length": length}
    cells: dict[str, int] = alloc["cells"]
    used = set(cells.values())
    problems: list[str] = []
    added = 0
    for path in sorted(MACHINES.rglob("*.json")):
        doc = json.loads(path.read_text())
        m = doc.get("machine") if isinstance(doc.get("machine"), dict) else doc
        name = m.get("name")
        if not isinstance(name, str) or not name or declares_own(m) or name in cells:
            continue
        if not args.write:
            problems.append(f"{name}: no notification cell allocated")
            continue
        free = next((c for c in range(offset, offset + length) if c not in used), None)
        if free is None:
            raise SystemExit(f"the {BAND_ID} band is full ({length} cells)")
        cells[name] = free
        used.add(free)
        added += 1
    if len(cells) != len(set(cells.values())):
        problems.append("a cell is allocated twice")
    if any(not (offset <= c < offset + length) for c in cells.values()):
        problems.append("a cell lies outside the band")
    if args.write:
        alloc["cells"] = dict(sorted(cells.items()))
        ALLOCATION.write_text(json.dumps(alloc, indent=2, ensure_ascii=False) + "\n")
        print(f"mutation cells: {added} allocated, {len(cells)} held in [{offset}:{offset + length - 1}]")
    for p in problems[:20]:
        print(f"  {p}", file=sys.stderr)
    if problems:
        print(f"mutation cells: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    if not args.write:
        print(f"mutation cells: every machine has its notification cell ({len(cells)} held)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
