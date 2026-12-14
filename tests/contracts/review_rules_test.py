#!/usr/bin/env python3
"""The domains' review rules (owner, 2026-12-14; localAssetStorageStack#8).

They live with the domain, in domains/review-rules/<domain>.json, and the
localAssetStorageStack lifecycle service enacts them. These checks hold what
the lifecycle refuses to load, so a rules change fails here first: a file named
for its domain, a domain the corpus knows, no delimiter claimed twice, no
engine or starter role as a person's step, and agent scopes inside the ceiling.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RULES = REPO_ROOT / "domains" / "review-rules"
SCHEMA = REPO_ROOT / "schemas" / "review-rules.schema.json"
MANIFEST = REPO_ROOT / "domains" / "domain-manifest.json"
AGENT_SCOPE_CEILING = {"frame:read", "frame:return", "pod:read", "pod:write"}


def load(path: Path):
    return json.loads(path.read_text())


def known_domains() -> set[str]:
    domains = load(MANIFEST)["domains"]
    if isinstance(domains, dict):
        return set(domains)
    return {d.get("slug") or d.get("domain") or d.get("name") for d in domains}


class ReviewRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = sorted(RULES.glob("*.json"))
        cls.rules = [(p, load(p)) for p in cls.files]

    def test_ifrs_rules_are_present(self) -> None:
        self.assertIn("ifrs-accounting.json", [p.name for p in self.files])

    def test_each_file_is_named_for_a_known_domain(self) -> None:
        known = known_domains()
        for path, rules in self.rules:
            self.assertEqual(path.name, f"{rules['domain']}.json", path)
            self.assertIn(rules["domain"], known, f"{path.name}: not a domain in domain-manifest.json")

    def test_no_delimiter_is_claimed_twice(self) -> None:
        seen: dict[str, str] = {}
        for _, rules in self.rules:
            for delimiter in rules["caseDelimiters"]:
                self.assertNotIn(delimiter, seen, f"{delimiter} claimed by {seen.get(delimiter)} and {rules['domain']}")
                seen[delimiter] = rules["domain"]

    def test_lifecycle_limits(self) -> None:
        for path, rules in self.rules:
            self.assertFalse({"engine", "starter"} & set(rules["personSteps"]), path)
            self.assertLessEqual(set(rules["agentScopes"]), AGENT_SCOPE_CEILING, path)
            for role, step in rules["personSteps"].items():
                self.assertLessEqual(set(step["decisions"]), {"approve", "rework"}, f"{path.name} {role}")

    def test_ifrs_reviewer_is_never_the_preparer(self) -> None:
        ifrs = load(RULES / "ifrs-accounting.json")
        reviewer = ifrs["personSteps"]["reviewer"]
        self.assertEqual(reviewer["excludeIdentity"], "preparer")
        self.assertFalse(reviewer["mayWaiveExclusion"])
        self.assertNotIn("pod:write", ifrs["agentScopes"])

    def test_ifrs_approve_is_a_disposition_with_a_validated_approver(self) -> None:
        dispositions = load(RULES / "ifrs-accounting.json")["dispositions"]
        self.assertIn("approve", dispositions["decisions"])
        self.assertEqual(dispositions["approverExcludes"], "preparer")

    def test_schema_is_draft_2020_12(self) -> None:
        schema = load(SCHEMA)
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(
            set(schema["required"]),
            {"domain", "version", "caseDelimiters", "personSteps", "dispositions", "agentScopes"},
        )


if __name__ == "__main__":
    unittest.main()
