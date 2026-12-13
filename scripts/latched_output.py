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

Whether a machine latches is part of its designed behaviour, decided for that
machine by its need. It is never inferred from how its outputs relate: the RS
Flip Flop latches because that is what it is designed to do (owner,
2026-12-10). This script decides nothing. It resolves the inherited value and
checks that every machine in the corpus and the factory machine folders
declares it, explicitly, at the machine level, with a boolean wherever it is
declared lower down.

    latched_output.py --check   fail on a machine without it, or a non-boolean anywhere

Frozen factory deployments (`machine_factory/domains/*/deployments/`) are
immutable payloads and are never touched. Neither is a factory machine file
that its domain binds by digest in `machine-import-manifest.json` or
`asset-manifest.json` (energyInfrastructure's 187 legacy import clones and its
observation candidate): that file belongs to the domain's own package and its
gate, and changing it is that package's own revision.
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


def effective(machine: dict, seq: dict, event: dict) -> bool:
    """The latchedOutput a critical event's outputs take: event, then CES, then machine."""
    for level in (event, seq, machine):
        if isinstance(level.get(KEY), bool):
            return level[KEY]
    return False


def declare(doc: dict, value: bool) -> dict | None:
    """Put a decided latchedOutput on the machine, before perceptualMapping; None if it already has one."""
    machine = doc.get("machine") if isinstance(doc, dict) else None
    if not isinstance(machine, dict) or not isinstance(machine.get("sequences"), list) or KEY in machine:
        return None
    ordered = {}
    for k, v in machine.items():
        if k == "perceptualMapping":
            ordered[KEY] = bool(value)
        ordered[k] = v
    ordered.setdefault(KEY, bool(value))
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


def import_bound(domain: Path) -> set[Path]:
    """The files a domain's package binds by digest (machine-import-manifest.json, asset-manifest.json)."""
    bound = set()
    for name in ("machine-import-manifest.json", "asset-manifest.json"):
        manifest = domain / name
        if manifest.is_file():
            data = json.loads(manifest.read_text())
            entries = data.get("files") or data.get("assets") or []
            bound |= {(domain / e["path"]).resolve() for e in entries
                      if isinstance(e, dict) and "sha256" in e and "path" in e}
    return bound


def machine_files() -> list[Path]:
    files = sorted((REPO / "machines").rglob("*.json"))
    for d in sorted((REPO / "machine_factory" / "domains").iterdir()):
        if not d.is_dir():
            continue
        bound = import_bound(d)
        for sub in ("machines", "candidate-machines"):
            if (d / sub).is_dir():
                files += [f for f in sorted((d / sub).rglob("*.json")) if f.resolve() not in bound]
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", required=True)
    ap.parse_args()
    missing, machines, latched = [], 0, 0
    for path in machine_files():
        doc = json.loads(path.read_text(encoding="utf-8"))
        machine = doc.get("machine") if isinstance(doc, dict) else None
        if not isinstance(machine, dict) or not isinstance(machine.get("sequences"), list):
            continue
        machines += 1
        missing += [f"{path.relative_to(REPO)}: {where}" for where in undeclared(machine)]
        latched += machine.get(KEY) is True
    for line in missing[:20]:
        print(f"latched-output: missing or not boolean in {line}")
    print(f"latched-output: {machines} machines, {latched} latch at machine level, {len(missing)} problem(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
