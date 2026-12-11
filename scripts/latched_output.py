#!/usr/bin/env python3
"""Declare every output's latchedOutput explicitly (RealityEngine_CI#1028).

Whether an output is single-shot or latched is a characteristic of the
Perception Engine, realized from the machine declaration (owner, 2026-12-10):

- `latchedOutput: false` (and the default when it is absent) is single-shot:
  the output is presented at the step its final event matches and is 0 at the
  next step without a match.
- `latchedOutput: true` latches: the output keeps its value until another
  final event of the machine matches and presents its own.

It is inherited (owner, 2026-12-10): it may be declared on the machine, on a
CES (`sequences[]`) or on a critical event (`events[]`). A critical event's
outputs take the nearest declaration (critical event, then CES, then machine),
and none at all means single-shot. One tag on the machine latches everything
it presents; a tag lower down overrides it for that CES or critical event.

The model is the RS Flip Flop: SET presents [1,0] and RESET [0,1], and Q holds
between them.

Every machine in the corpus and the factory machine folders declares it
explicitly at the machine level, and nothing lower down. The rule applied here:
- a machine latches when another final event, in a different CES, can replace
  its output (at least two distinct output vectors presented from at least two
  CESs), as SET and RESET do;
- otherwise it is single-shot, because a latch nothing can replace would never
  change again.
A machine author may change the machine's value or override it on a CES or
critical event; `--check` requires a boolean on every machine and a boolean
wherever it is declared lower down.

    latched_output.py --write   declare it on every machine that lacks it
    latched_output.py --check   fail on a machine without it, or a non-boolean anywhere

Frozen factory deployments (`machine_factory/domains/*/deployments/`) are
immutable payloads and are never touched.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
KEY = "latchedOutput"


def outputs(machine: dict):
    for seq in machine.get("sequences") or []:
        for ev in seq.get("events") or []:
            for out in ev.get("outputEvents") or []:
                yield seq.get("id"), out


def latches(machine: dict) -> bool:
    """True when another final event in a different CES can replace the output."""
    pairs = [(sid, json.dumps(out.get("vector"))) for sid, out in outputs(machine)]
    return len({v for _, v in pairs}) >= 2 and len({s for s, _ in pairs}) >= 2


def effective(machine: dict, seq: dict, event: dict) -> bool:
    """The latchedOutput a critical event's outputs take: event, then CES, then machine."""
    for level in (event, seq, machine):
        if isinstance(level.get(KEY), bool):
            return level[KEY]
    return False


def declare(doc: dict) -> dict | None:
    """Return the document with latchedOutput on its machine, or None if already declared."""
    machine = doc.get("machine") if isinstance(doc, dict) else None
    if not isinstance(machine, dict) or not isinstance(machine.get("sequences"), list) or KEY in machine:
        return None
    value = latches(machine)
    ordered = {}
    for k, v in machine.items():
        if k == "perceptualMapping":
            ordered[KEY] = value
        ordered[k] = v
    ordered.setdefault(KEY, value)
    doc["machine"] = ordered
    return doc


def undeclared(machine: dict) -> list[str]:
    """Where latchedOutput is absent from the machine or not a boolean anywhere."""
    bad = [] if isinstance(machine.get(KEY), bool) else ["machine"]
    for seq in machine.get("sequences") or []:
        if KEY in seq and not isinstance(seq[KEY], bool):
            bad.append(f"CES {seq.get('id')}")
        for ev in seq.get("events") or []:
            if KEY in ev and not isinstance(ev[KEY], bool):
                bad.append(f"critical event {ev.get('id')}")
    return bad


def machine_files() -> list[Path]:
    files = sorted((REPO / "machines").rglob("*.json"))
    for d in sorted((REPO / "machine_factory" / "domains").iterdir()):
        for sub in ("machines", "candidate-machines"):
            files += sorted((d / sub).rglob("*.json")) if (d / sub).is_dir() else []
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = ap.parse_args()
    missing, written, machines, latched = [], 0, 0, 0
    for path in machine_files():
        raw = path.read_text(encoding="utf-8")
        doc = json.loads(raw)
        machine = doc.get("machine") if isinstance(doc, dict) else None
        if not isinstance(machine, dict) or not isinstance(machine.get("sequences"), list):
            continue
        machines += 1
        if args.write and declare(doc) is not None:
            ascii_only = raw == json.dumps(json.loads(raw), indent=2, ensure_ascii=True) + "\n"
            path.write_text(json.dumps(doc, indent=2, ensure_ascii=ascii_only) + "\n", encoding="utf-8")
            written += 1
        machine = doc["machine"]
        for where in undeclared(machine):
            missing.append(f"{path.relative_to(REPO)}: {where}")
        latched += machine.get(KEY) is True
    if args.write:
        print(f"latched-output: declared on {written} machine(s); {latched} of {machines} latch")
        return 0
    for line in missing[:20]:
        print(f"latched-output: missing or not boolean in {line}")
    print(f"latched-output: {machines} machines, {latched} latch at machine level, {len(missing)} problem(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
