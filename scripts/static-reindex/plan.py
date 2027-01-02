#!/usr/bin/env python3
"""Plan the full static re-index (RealityEngine_Machines#557; owner, 2027-01-01).

Dry run only: it reads the corpus and the energy-infrastructure factory package,
proposes a band per domain, builds the old-cell -> new-cell map, previews the
rewrite of every cell region in every machine file, and checks the result. It
writes no machine file. The map it prints is a PROPOSAL until the owner freezes
the band rule and the shared-cell dispositions (plan: freeze 2027-01-08).

The proposed rule, every step deterministic so any rerun gives the same map:

1. Fixed ranges keep their absolute cells: the reserved bands and service lanes of
   domains/region-allocation.json, and the EI native band of the package's
   identity decision (EI02). A corpus cell inside a fixed range maps to itself,
   and so does every cell of a machine region that touches one: a composed region
   spanning a service lane and the cells beside it stays whole. Those cells are
   PINNED and count as fixed.
2. Each corpus domain gets one contiguous band. Domains are taken in ascending
   slug order, and each takes the lowest start that is a multiple of BLOCK (64,
   the clone-space and EI02 block) from which the whole band avoids every fixed
   range and every band already placed (first fit). Its length is the domain's
   used-cell count times (1 + headroom), rounded up to a multiple of BLOCK.
   At the default headroom of 0.20 every corpus band fits below the
   mutation-notification band (17408); at 0.25 transportation does not.
3. Within a band, the domain's used cells map in ascending old order to
   consecutive new cells. A region's cells are all used, so every region stays
   contiguous, and every overlap inside a domain is preserved exactly.
4. A cell used by more than one domain is SPLIT by default: each domain gets its
   own copy in its own band. A cell whose coupling is declared in metadata (an
   interconnection, or an mqttIntegration / upstreamOutputRegion reference) is a
   BUS candidate instead. The owner decides each bus; until then the plan
   reports them and splits them.
4b. A region inside an entry that names its `sourceDomain` (a PE input
   composition) maps through that domain's cells: it describes the source
   machine's region, not the file's own.
5. Energy-infrastructure follows its own EI02 plan: seed machine i, in ascending
   (old input offset, name) order, takes block i of the EI band, input at +0 and
   output at +32. A machine already in the band keeps its block.

Usage:
  python3 scripts/static-reindex/plan.py                 # summary
  python3 scripts/static-reindex/plan.py --json OUT      # the full plan
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterator

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "machines" / "domains"
EI_DIR = REPO / "machine_factory" / "domains" / "energyInfrastructure"
EI_SLUG = "energy-infrastructure"
BLOCK = 64


def machine_files(base: Path) -> Iterator[tuple[Path, dict[str, Any]]]:
    for p in sorted(base.rglob("*.json")):
        if "node_modules" in p.parts:
            continue
        try:
            doc = json.loads(p.read_text())
        except (ValueError, UnicodeDecodeError):
            continue
        m = doc.get("machine") if isinstance(doc, dict) else None
        if isinstance(m, dict) and isinstance(m.get("perceptualMapping"), dict):
            yield p, doc


def regions(o: Any, path: str = "", src: str | None = None) -> Iterator[tuple[str, dict[str, Any], str | None]]:
    """Every {offset, length} dict in a machine document, with its key path and the
    nearest enclosing entry's `sourceDomain` (None when the region is the file's own)."""
    if isinstance(o, dict):
        if isinstance(o.get("sourceDomain"), str):
            src = o["sourceDomain"]
        if isinstance(o.get("offset"), int) and isinstance(o.get("length"), int) and not isinstance(o.get("offset"), bool):
            yield path, o, src
        for k, v in o.items():
            yield from regions(v, f"{path}.{k}", src)
    elif isinstance(o, list):
        for v in o:
            yield from regions(v, f"{path}[]", src)


def cells(r: dict[str, Any]) -> range:
    return range(r["offset"], r["offset"] + r["length"])


def fixed_ranges() -> list[tuple[int, int, str]]:
    ra = json.loads((REPO / "domains" / "region-allocation.json").read_text())
    out = [(b["offset"], b["offset"] + b["length"], b["id"]) for b in ra["reservedBands"]]
    out += [(s["offset"], s["offset"] + s["length"], s["id"]) for s in ra["serviceLanes"]]
    ei = json.loads((EI_DIR / "identity-decision.json").read_text())["nativeAllocation"]
    out.append((ei["offset"], ei["offset"] + ei["length"], f"{EI_SLUG} (EI02 native band)"))
    return sorted(out)


def _runs(cs: list[int]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for c in cs:
        if out and out[-1][1] == c:
            out[-1] = (out[-1][0], c + 1)
        else:
            out.append((c, c + 1))
    return out


def in_fixed(c: int, fixed: list[tuple[int, int, str]]) -> bool:
    return any(lo <= c < hi for lo, hi, _ in fixed)


def place(start: int, length: int, fixed: list[tuple[int, int, str]]) -> int:
    s = math.ceil(start / BLOCK) * BLOCK
    while True:
        clash = [hi for lo, hi, _ in fixed if s < hi and lo < s + length]
        if not clash:
            return s
        s = math.ceil(max(clash) / BLOCK) * BLOCK


def plan(headroom: float) -> dict[str, Any]:
    fixed = fixed_ranges()
    # ── corpus ────────────────────────────────────────────────────────────
    docs: dict[str, list[tuple[Path, dict[str, Any]]]] = collections.defaultdict(list)
    for p, doc in machine_files(CORPUS):
        docs[p.relative_to(CORPUS).parts[0]].append((p, doc))
    dom_of: dict[str, str] = {}
    writes: dict[int, set[str]] = collections.defaultdict(set)
    reads: dict[int, set[str]] = collections.defaultdict(set)
    used: dict[str, set[int]] = collections.defaultdict(set)
    declared: set[tuple[str, str]] = set()
    upstream_cells: set[int] = set()
    for dom, items in docs.items():
        for _, doc in items:
            m = doc["machine"]
            dom_of[m["name"]] = dom
            pm = m["perceptualMapping"]
            for c in cells(pm["input"]):
                reads[c].add(m["name"]); used[dom].add(c)
            for c in cells(pm["output"]):
                writes[c].add(m["name"]); used[dom].add(c)
            md = m.get("metadata") or {}
            for ic in md.get("interconnections") or []:
                declared.add((ic.get("sourceMachine"), ic.get("targetMachine")))
            for key in ("upstreamOutputRegion",):
                if isinstance(md.get(key), dict):
                    upstream_cells.update(cells(md[key]))
            mi = md.get("mqttIntegration") or {}
            if isinstance(mi.get("inputRegion"), dict):
                upstream_cells.update(cells(mi["inputRegion"]))
    pinned: set[int] = set()
    for dom, items in docs.items():
        for _, doc in items:
            pm = doc["machine"]["perceptualMapping"]
            for side in ("input", "output"):
                r = pm[side]
                if any(in_fixed(c, fixed) for c in cells(r)):
                    pinned.update(cells(r))
    pinned -= {c for c in pinned if in_fixed(c, fixed)}
    for lo, hi in _runs(sorted(pinned)):
        fixed.append((lo, hi, "pinned (region touching a fixed range)"))
    fixed.sort()
    shared: dict[int, dict[str, Any]] = {}
    for c in sorted(set(writes) | set(reads)):
        doms = sorted({dom_of[n] for n in writes[c] | reads[c]})
        if len(doms) < 2:
            continue
        cross = sorted((a, b) for a in writes[c] for b in reads[c] if dom_of[a] != dom_of[b])
        evidence = []
        if any((a, b) in declared or (b, a) in declared for a, b in cross):
            evidence.append("interconnection")
        if c in upstream_cells:
            evidence.append("mqttIntegration/upstreamOutputRegion")
        kind = ("input-overlap" if not cross else "bus-candidate" if evidence else "undeclared-write-read")
        shared[c] = {"domains": doms, "kind": kind, "evidence": evidence,
                     "writers": sorted(writes[c]), "readers": sorted(reads[c])}
    bands: dict[str, dict[str, Any]] = {}
    cell_map: dict[str, dict[int, int]] = {}
    occupied = list(fixed)
    for dom in sorted(used):
        movable = sorted(c for c in used[dom] if not in_fixed(c, fixed))
        length = max(BLOCK, math.ceil(len(movable) * (1 + headroom) / BLOCK) * BLOCK)
        start = place(0, length, occupied)
        occupied.append((start, start + length, dom))
        bands[dom] = {"offset": start, "length": length, "usedCells": len(movable),
                      "fixedCellsKept": len(used[dom]) - len(movable)}
        cm = {c: start + i for i, c in enumerate(movable)}
        cm.update({c: c for c in used[dom] if in_fixed(c, fixed)})
        cell_map[dom] = cm
    # ── energy-infrastructure (EI02) ──────────────────────────────────────
    ei = json.loads((EI_DIR / "identity-decision.json").read_text())["nativeAllocation"]
    lay = ei["blockLayout"]
    ei_docs = list(machine_files(EI_DIR / "machines")) + list(machine_files(EI_DIR / "candidate-machines"))
    in_band = [(p, d) for p, d in ei_docs if ei["offset"] <= d["machine"]["perceptualMapping"]["input"]["offset"] < ei["offset"] + ei["length"]]
    seeds = sorted((d for _, d in ei_docs if (_, d) not in in_band),
                   key=lambda d: (d["machine"]["perceptualMapping"]["input"]["offset"], d["machine"]["name"]))
    ei_map: dict[int, int] = {}
    ei_problems = []
    for i, d in enumerate(seeds):
        pm = d["machine"]["perceptualMapping"]
        base = ei["offset"] + i * ei["blockLength"]
        for side, key in (("input", "input"), ("output", "output")):
            r = pm[side]
            if r["length"] > lay[key]["length"]:
                ei_problems.append(f"{d['machine']['name']}: {side} length {r['length']} exceeds the EI02 block's {lay[key]['length']}")
            for j, c in enumerate(cells(r)):
                if c in ei_map and ei_map[c] != base + lay[key]["relativeOffset"] + j:
                    ei_problems.append(f"cell {c} shared inside EI: block layout cannot keep it")
                ei_map[c] = base + lay[key]["relativeOffset"] + j
    taken_blocks = {(d["machine"]["perceptualMapping"]["input"]["offset"] - ei["offset"]) // ei["blockLength"] for _, d in in_band}
    clash = sorted(taken_blocks & set(range(len(seeds))))
    if clash:
        ei_problems.append(f"seed blocks {clash} are already held by in-band machines")
    for _, d in in_band:
        for side in ("input", "output"):
            for c in cells(d["machine"]["perceptualMapping"][side]):
                ei_map[c] = c
    bands[EI_SLUG] = {"offset": ei["offset"], "length": ei["length"], "seedMachines": len(seeds),
                      "inBandMachines": len(in_band), "rule": "EI02 blocks"}
    # ── rewrite preview and checks ────────────────────────────────────────
    field_counts: collections.Counter[str] = collections.Counter()
    unmapped: list[str] = []
    split_regions: list[str] = []
    for dom, items in list(docs.items()) + [(EI_SLUG, ei_docs)]:
        cm = ei_map if dom == EI_SLUG else cell_map[dom]
        for p, doc in items:
            for path, r, src in regions(doc):
                field_counts[path] += 1
                rcm = cell_map.get(src, cm) if (src and dom != EI_SLUG) else cm
                new = []
                for c in cells(r):
                    if c in rcm:
                        new.append(rcm[c])
                    elif c in cm:
                        new.append(cm[c])
                    else:
                        owners = [d for d, m in cell_map.items() if c in m]
                        if dom != EI_SLUG and len(owners) == 1:
                            new.append(cell_map[owners[0]][c])
                        elif in_fixed(c, fixed):
                            new.append(c)
                        else:
                            new.append(None)
                if None in new:
                    unmapped.append(f"{p.relative_to(REPO)} {path} {r['offset']}+{r['length']}")
                elif new != list(range(new[0], new[0] + len(new))) if new else False:
                    split_regions.append(f"{p.relative_to(REPO)} {path} {r['offset']}+{r['length']}")
    # New layout must not overlap across domains (outside fixed ranges).
    owner_new: dict[int, str] = {}
    overlaps = 0
    for dom, cm in list(cell_map.items()) + [(EI_SLUG, ei_map)]:
        for old, new in cm.items():
            if in_fixed(new, fixed) and dom != EI_SLUG:
                continue
            if new in owner_new and owner_new[new] != dom:
                overlaps += 1
            owner_new[new] = dom
    kinds = collections.Counter(v["kind"] for v in shared.values())
    return {
        "status": "PROPOSAL (RealityEngine_Machines#557): not frozen, writes nothing",
        "rule": {"block": BLOCK, "headroom": headroom, "domainOrder": "ascending slug",
                 "sharedCellDefault": "split", "energyInfrastructure": "EI02 blocks"},
        "fixedRanges": [{"offset": lo, "length": hi - lo, "id": n} for lo, hi, n in fixed],
        "bands": bands,
        "highestCorpusCell": max(b["offset"] + b["length"] for d, b in bands.items() if d != EI_SLUG),
        "sharedCells": {"total": len(shared), "byKind": dict(kinds),
                        "byDomainPair": dict(collections.Counter(" + ".join(v["domains"]) for v in shared.values()).most_common()),
                        "cells": {str(c): v for c, v in shared.items()}},
        "regionFields": dict(field_counts.most_common()),
        "checks": {"unmappedRegions": len(unmapped), "nonContiguousRegions": len(split_regions),
                   "crossDomainOverlapsAfter": overlaps, "eiProblems": ei_problems},
        "unmappedRegions": unmapped[:200],
        "nonContiguousRegions": split_regions[:200],
        "cellMap": {d: {str(k): v for k, v in sorted(m.items())} for d, m in cell_map.items()} | {EI_SLUG: {str(k): v for k, v in sorted(ei_map.items())}},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--headroom", type=float, default=0.20, help="growth room per band (default 0.20)")
    ap.add_argument("--json", type=Path, help="write the full plan here")
    a = ap.parse_args()
    pl = plan(a.headroom)
    if a.json:
        a.json.write_text(json.dumps(pl, indent=1, sort_keys=True) + "\n")
    print(pl["status"])
    print(f"{'domain':24} {'band':>17} {'used':>6}")
    for d, b in pl["bands"].items():
        print(f"{d:24} [{b['offset']:6},{b['offset'] + b['length']:6}) {b.get('usedCells', b.get('seedMachines', '')):>6}")
    print("highest corpus cell:", pl["highestCorpusCell"])
    print("shared cells:", pl["sharedCells"]["total"], pl["sharedCells"]["byKind"])
    print("region fields:", sum(pl["regionFields"].values()), "in", len(pl["regionFields"]), "kinds")
    print("checks:", json.dumps(pl["checks"]))
    return 0 if not any(pl["checks"][k] for k in ("unmappedRegions", "nonContiguousRegions", "crossDomainOverlapsAfter")) and not pl["checks"]["eiProblems"] else 1


if __name__ == "__main__":
    sys.exit(main())
