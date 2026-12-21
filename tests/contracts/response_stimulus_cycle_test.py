#!/usr/bin/env python3
"""Guardrail against direct response->stimulus 2-cycles (RealityEngine_Machines#233).

Two machines A and B form a direct response->stimulus 2-cycle when A's output
region overlaps B's input region AND B's output region overlaps A's input
region, causing each response to immediately overwrite the stimulus that caused
it on every step.

Only explicitly declared ring-latch hardware fixtures may form a 2-cycle.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MACHINES_DIR = REPO_ROOT / "machines"

# Intentional cross-coupled hardware fixtures allowed to form a 2-cycle.
ALLOWED_TWO_CYCLES: frozenset[frozenset[str]] = frozenset({
    frozenset({
        "machines/domains/digital-logic/RSRingLatchStageA.json",
        "machines/domains/digital-logic/RSRingLatchStageB.json",
    }),
})


def _span(region: dict | None) -> tuple[int, int] | None:
    if not isinstance(region, dict):
        return None
    offset = region.get("offset")
    length = region.get("length")
    if isinstance(offset, int) and isinstance(length, int) and length > 0:
        return (offset, offset + length)
    return None


def _overlaps(a: tuple[int, int] | None, b: tuple[int, int] | None) -> bool:
    return a is not None and b is not None and a[0] < b[1] and b[0] < a[1]


class ResponseStimulusCycleTests(unittest.TestCase):
    def test_no_unintended_direct_response_stimulus_two_cycles(self) -> None:
        entries: list[tuple[str, tuple[int, int] | None, tuple[int, int] | None]] = []
        for path in sorted(MACHINES_DIR.rglob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            machine = doc.get("machine") if isinstance(doc, dict) else None
            if not isinstance(machine, dict):
                continue
            pm = machine.get("perceptualMapping") or {}
            rel = str(path.relative_to(REPO_ROOT))
            entries.append((rel, _span(pm.get("input")), _span(pm.get("output"))))

        unexpected: list[str] = []
        for idx, (p1, i1, o1) in enumerate(entries):
            for p2, i2, o2 in entries[idx + 1:]:
                if _overlaps(o1, i2) and _overlaps(o2, i1):
                    if frozenset({p1, p2}) not in ALLOWED_TWO_CYCLES:
                        unexpected.append(
                            f"{p1} (in={i1}, out={o1}) <-> {p2} (in={i2}, out={o2})"
                        )

        self.assertEqual(
            unexpected,
            [],
            "Unexpected direct response->stimulus 2-cycle(s) found:\n  "
            + "\n  ".join(unexpected),
        )


if __name__ == "__main__":
    unittest.main()
