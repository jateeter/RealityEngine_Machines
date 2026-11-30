#!/usr/bin/env python3
"""A machine's CESs are disjoint (RealityEngine_CI SURFACE_SPEC "CESs are disjoint").

    scripts/check-ces-disjoint.py --check     # gate (validate-corpus.sh)
    scripts/check-ces-disjoint.py --report    # every violation found

Owner, 2026-11-29 (RealityEngine_CI#911): a machine is interned only if its
CESs are disjoint, because a K-line's path is a word of exactly one CES's
regular expression. A Reality Event may be shared between CESs; what is unique
to a CES is the event's role there, named by (sequence, event id). The CESs are
disjoint when both hold:
  1. within one sequence an event id appears once, so each role has one set of
     meta information (next-active list, initial and final attributes, outputs);
  2. every nextEventIds entry names an event of its own sequence (the
     closed-CES rule, owner 2026-11-27).

The engines refuse such a machine at boot and answer 422 on POST; this gate
lands the rule in the corpus first. There is no baseline.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MACHINES = REPO_ROOT / "machines"


def machine_violations(machine: dict) -> list[tuple[str, list[str]]]:
    """(reason, event ids) for each way the machine's CESs fail to be disjoint."""
    out: list[tuple[str, list[str]]] = []
    for ces in machine.get("sequences") or []:
        if not isinstance(ces, dict):
            continue
        sid = str(ces.get("id", "?"))
        ids = [str(e.get("id")) for e in ces.get("events") or [] if isinstance(e, dict)]
        seen: set[str] = set()
        repeated = sorted({i for i in ids if i in seen or seen.add(i)})
        if repeated:
            out.append((f"sequence {sid} repeats an event id", repeated))
        own = set(ids)
        crossing = sorted({str(n) for e in ces.get("events") or [] if isinstance(e, dict)
                           for n in e.get("nextEventIds") or [] if str(n) not in own})
        if crossing:
            out.append((f"sequence {sid} names next events outside its CES", crossing))
    return out


def violations(roots: list[Path]) -> list[str]:
    found: list[str] = []
    for root in roots:
        for path in sorted(root.rglob("*.json")):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue  # schema validation reports unreadable files
            machine = doc.get("machine", doc) if isinstance(doc, dict) else None
            if not isinstance(machine, dict) or "sequences" not in machine:
                continue
            rel = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
            for reason, events in machine_violations(machine):
                found.append(f"{machine.get('name', '?')} ({rel}): {reason}: {', '.join(events)}")
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--report", action="store_true")
    ap.add_argument("--root", action="append", type=Path,
                    help="a machines directory to read (repeatable; default: machines/)")
    args = ap.parse_args()
    found = violations(args.root or [MACHINES])
    stream = sys.stderr if args.check else sys.stdout
    for line in found:
        print(f"ces-disjoint: {line}", file=stream)
    if found:
        print(f"ces-disjoint: {len(found)} violation(s)", file=stream)
        return 1 if args.check else 0
    print("ces-disjoint: OK (every role is one CES's; no next-active list leaves its CES)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
