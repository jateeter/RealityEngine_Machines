#!/usr/bin/env python3
"""The trigger-dispatch inventory of the corpus: the counts engine tests read.

No repository pins a corpus count (owner, 2026-12-20; RealityEngine_CI#1101). An
engine's trigger-dispatch walk (RealityEngine_CPP tests/e2e_ai_trigger_dispatch.cpp,
RealityEngine_LSP tests/core-tests.lisp) compares what it walked with this, the
corpus's own declaration, rather than with a literal.

A machine is trigger-dispatched when its metadata has a non-empty
`triggerConfig.rules`, an `agentBinding` object, and a dispatch agent and trigger:
`agentBinding.agent` (else `dispatchableAgent`) and `agentBinding.trigger` (else
`aiTrigger`), both non-empty strings. Its input sequences are the entries of
`machine.inputSequences`.

Only declarative counts are here. What an engine produces from those sequences
(outputs, envelopes) is judged by the five voters' agreement in the regression
(`machine-output-parity`, `escalation-dispatch`), never by a number.

Usage: trigger_dispatch_inventory.py [--machines DIR]   (prints JSON)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _string(value: object) -> str:
    return value if isinstance(value, str) else ""


def dispatched(document: dict) -> bool:
    machine = document.get("machine") if isinstance(document.get("machine"), dict) else {}
    metadata = machine.get("metadata") if isinstance(machine.get("metadata"), dict) else {}
    trigger_config = metadata.get("triggerConfig") if isinstance(metadata.get("triggerConfig"), dict) else {}
    rules = trigger_config.get("rules")
    binding = metadata.get("agentBinding")
    if not isinstance(rules, list) or not rules or not isinstance(binding, dict):
        return False
    agent = _string(binding.get("agent")) or _string(metadata.get("dispatchableAgent"))
    trigger = _string(binding.get("trigger")) or _string(metadata.get("aiTrigger"))
    return bool(agent and trigger)


def inventory(machines_dir: Path) -> dict:
    machines = 0
    sequences = 0
    for path in sorted(machines_dir.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict) or not dispatched(document):
            continue
        machines += 1
        declared = document["machine"].get("inputSequences")
        if isinstance(declared, list):
            sequences += len(declared)
    return {"machinesWithTriggers": machines, "inputSequences": sequences}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--machines", type=Path, default=Path(__file__).resolve().parents[1] / "machines")
    args = parser.parse_args()
    if not args.machines.is_dir():
        print(f"trigger_dispatch_inventory: no corpus at {args.machines}", file=sys.stderr)
        return 2
    print(json.dumps(inventory(args.machines), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
