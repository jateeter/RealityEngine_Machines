"""scripts/trigger_dispatch_inventory.py counts what the engines' trigger-dispatch
walks count (RealityEngine_CI#1101, Machines#584). Its definition is pinned here,
on fixtures; its count is never pinned anywhere."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("trigger_dispatch_inventory",
                                              REPO_ROOT / "scripts" / "trigger_dispatch_inventory.py")
INVENTORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INVENTORY)


def machine(metadata: dict, sequences: int) -> dict:
    return {"machine": {"name": "m", "metadata": metadata,
                        "inputSequences": [{"name": f"s{i}", "events": []} for i in range(sequences)]}}


class TriggerDispatchInventoryTest(unittest.TestCase):
    def test_counts_only_dispatched_machines_and_their_sequences(self) -> None:
        rules = {"triggerConfig": {"rules": [{"when": "x"}]}}
        cases = {
            "domains/a/bound.json": machine({**rules, "agentBinding": {"agent": "ag", "trigger": "tr"}}, 3),
            "domains/a/fallback.json": machine({**rules, "agentBinding": {}, "dispatchableAgent": "ag",
                                                "aiTrigger": "tr"}, 2),
            "domains/b/no-rules.json": machine({"triggerConfig": {"rules": []},
                                                "agentBinding": {"agent": "ag", "trigger": "tr"}}, 5),
            "domains/b/no-binding.json": machine({**rules, "dispatchableAgent": "ag", "aiTrigger": "tr"}, 7),
            "domains/b/no-trigger.json": machine({**rules, "agentBinding": {"agent": "ag"}}, 11),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, doc in cases.items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(json.dumps(doc), encoding="utf-8")
            self.assertEqual(INVENTORY.inventory(root), {"machinesWithTriggers": 2, "inputSequences": 5})


if __name__ == "__main__":
    unittest.main()
