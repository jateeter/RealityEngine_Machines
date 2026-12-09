#!/usr/bin/env python3
"""The voting set is written once per language, and every quorum spec imports it.

RealityEngine_CI/docs/QUORUM_CONTRACT.md section 1: quorum is N-of-N over the
voters, 5-of-5 since 2026-12-09 (RealityEngine_CI#839). A spec that kept its own
`['cpp', 'lsp', 'scala']` would silently go on judging three of five voters, and
a 3-1-1 world would read as a formed quorum. So:

- scripts/voting_set.py and tests/support/voting-set.ts list the same runtimes;
- no integration spec declares its own runtime list;
- when the sibling RealityEngine_CI checkout is present, this copy equals its
  scripts/lib/voting_set.py, the authority.
"""
from __future__ import annotations

import importlib.util
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem + "_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VOTING = load(ROOT / "scripts" / "voting_set.py")


class VotingSet(unittest.TestCase):
    def test_rust_and_go_vote_and_ts_does_not(self):
        self.assertEqual(VOTING.VOTING_RUNTIMES, ("cpp", "lsp", "scala", "rust", "go"))
        self.assertEqual(VOTING.QUORUM_NAME, "5-of-5")
        self.assertFalse(VOTING.is_voting_runtime("ts"))

    def test_typescript_form_matches(self):
        text = (ROOT / "tests" / "support" / "voting-set.ts").read_text()
        match = re.search(r"export const VOTERS = \[([^\]]*)\] as const;", text)
        self.assertIsNotNone(match, "tests/support/voting-set.ts must export VOTERS")
        listed = tuple(re.findall(r"'([a-z]+)'", match.group(1)))
        self.assertEqual(listed, VOTING.VOTING_RUNTIMES)

    def test_no_spec_declares_its_own_runtime_list(self):
        pattern = re.compile(r"^const \w+ = \[\s*'cpp'", re.M)
        offenders = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "tests").rglob("*.ts"))
                     if "support" not in p.parts and pattern.search(p.read_text())]
        self.assertEqual(offenders, [], "import VOTERS from tests/support/voting-set.ts instead")

    def test_matches_ci_authority_when_present(self):
        ci = Path(os.environ.get("REALITY_ENGINE_CI_DIR") or ROOT.parent / "RealityEngine_CI")
        authority = ci / "scripts" / "lib" / "voting_set.py"
        if not authority.is_file():
            self.skipTest(f"no RealityEngine_CI checkout at {ci}")
        self.assertEqual(load(authority).VOTING_RUNTIMES, VOTING.VOTING_RUNTIMES)


if __name__ == "__main__":
    unittest.main()
