#!/usr/bin/env python3
"""Give every corpus machine its notification cell and its clearer
(RealityEngine_CI SURFACE_SPEC "Re-deployment"; RealityEngine_CI#972).

Each machine reserves one ISRE element, its notification cell `a`, in the
`mutation-notification` band of domains/domain-registry.json, and carries one
CES that clears it, R = a -> !a: a single initial-and-final event that matches
`a` (value 1, threshold 0.5) and presents [0] on the same cell. It is bound to
the cell through the machine's own `mutation-bus` interconnection with role
`notification`, so it reads and writes outside the machine's perceptualMapping.

Cells are recorded in domains/mutation-bus-allocation.json, keyed by machine
name, and never reassigned: a machine added later takes the next free cell.

  --write   allocate and write every machine file
  --check   fail when a machine lacks its edge or clearer, carries a second
            clearer, or disagrees with the allocation (the default)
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
CLEARER_ID = "mutation-notify-clear"


def band() -> tuple[int, int]:
    for r in json.loads(REGISTRY.read_text())["rangePolicy"]["reservedRanges"]:
        if r.get("id") == BAND_ID:
            return int(r["offset"]), int(r["length"])
    raise SystemExit(f"{REGISTRY}: no reservedRange {BAND_ID}")


def edge(name: str, cell: int) -> dict:
    return {"id": f"mutation/{name}", "type": "mutation-bus", "role": "notification",
            "busInputRegion": {"offset": cell, "length": 1},
            "busOutputRegion": {"offset": cell, "length": 1}}


def clearer(name: str) -> dict:
    return {"id": CLEARER_ID, "name": "R = a -> !a", "bus": f"mutation/{name}",
            "events": [{"id": "mutation-notify-a", "isInitial": True,
                        "elements": [{"value": 1, "threshold": 0.5}],
                        "outputEvents": [{"id": "mutation-notify-not-a", "vector": [0]}]}]}


def machine_files() -> list[Path]:
    return sorted(p for p in MACHINES.rglob("*.json") if p.is_file())


def load_allocation(offset: int, length: int) -> dict:
    if ALLOCATION.exists():
        return json.loads(ALLOCATION.read_text())
    return {"schemaVersion": "1.0.0",
            "purpose": "Each machine's notification cell (SURFACE_SPEC 'Re-deployment'). Append-only: "
                       "a cell is never reassigned. Written by scripts/add-mutation-bus.py --write.",
            "band": {"id": BAND_ID, "offset": offset, "length": length},
            "cells": {}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    offset, length = band()
    alloc = load_allocation(offset, length)
    cells: dict[str, int] = alloc["cells"]
    used = set(cells.values())
    problems: list[str] = []
    changed = 0
    for path in machine_files():
        doc = json.loads(path.read_text())
        m = doc.get("machine") if isinstance(doc.get("machine"), dict) else doc
        name = m.get("name")
        if not isinstance(name, str) or not name:
            problems.append(f"{path.relative_to(REPO)}: no machine name")
            continue
        if name not in cells:
            if not args.write:
                problems.append(f"{name}: no notification cell allocated")
                continue
            free = next((c for c in range(offset, offset + length) if c not in used), None)
            if free is None:
                raise SystemExit(f"the {BAND_ID} band is full ({length} cells)")
            cells[name] = free
            used.add(free)
        cell = cells[name]
        md = m.setdefault("metadata", {})
        ics = md.setdefault("interconnections", [])
        want_edge, want_ces = edge(name, cell), clearer(name)
        bus_edges = [i for i, ic in enumerate(ics) if isinstance(ic, dict) and ic.get("type") == "mutation-bus"
                     and ic.get("role") == "notification"]
        clearers = [i for i, s in enumerate(m.get("sequences", [])) if s.get("id") == CLEARER_ID]
        ok = (len(bus_edges) == 1 and ics[bus_edges[0]] == want_edge
              and len(clearers) == 1 and m["sequences"][clearers[0]] == want_ces)
        if ok:
            continue
        if not args.write:
            problems.append(f"{name}: notification edge or clearer missing, duplicated or stale")
            continue
        for i in reversed(bus_edges):
            del ics[i]
        ics.append(want_edge)
        seqs = m.setdefault("sequences", [])
        for i in reversed(clearers):
            del seqs[i]
        seqs.append(want_ces)
        path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
        changed += 1
    dup = len(cells) - len(set(cells.values()))
    if dup:
        problems.append(f"{dup} cell(s) allocated twice")
    if any(not (offset <= c < offset + length) for c in cells.values()):
        problems.append("a cell lies outside the band")
    if args.write:
        alloc["cells"] = dict(sorted(cells.items()))
        ALLOCATION.write_text(json.dumps(alloc, indent=2, ensure_ascii=False) + "\n")
        print(f"mutation bus: {changed} machine file(s) written, {len(cells)} cell(s) allocated "
              f"in [{offset}:{offset + length - 1}]")
    for p in problems[:20]:
        print(f"  {p}", file=sys.stderr)
    if problems:
        print(f"mutation bus: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    if not args.write:
        print(f"mutation bus: every machine carries one notification edge and one clearer ({len(cells)} cells)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
