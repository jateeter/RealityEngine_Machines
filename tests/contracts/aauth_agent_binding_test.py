#!/usr/bin/env python3
"""Contract tests for AAUTH-09 (RealityEngine_Machines#597):
- AAuth draft 00 (§5.2 / §11.1.1) agent identifier validation on agentBinding
- Corpus audit enforcement (`scripts/audit-corpus.py`)
- Agent Provider directory resolution across all RE_A2A_DIRECTORY_PATH shapes
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from resolve_agent_provider import (  # noqa: E402
    AgentProviderResolutionError,
    is_valid_aauth_agent_id,
    parse_aauth_agent_id,
    resolve_agent_provider,
)

SAMPLE_AGENT_MACHINE = next(
    (REPO_ROOT / "machines").rglob("AGX001_aquaculture-water-quality-stability.json")
)


class AAuthAgentIdentifierTests(unittest.TestCase):
    def test_valid_draft_00_identifiers(self) -> None:
        valid_cases = [
            ("aauth:assistant@agents.realityengine.local", "assistant", None, "agents.realityengine.local"),
            ("aauth:agent.v1_alpha-2@a.b.example", "agent.v1_alpha-2", None, "a.b.example"),
            ("aauth:MyAgent@localhost", "MyAgent", None, "localhost"),
            ("aauth:agent+clone-01@agents.realityengine.local", "agent", "clone-01", "agents.realityengine.local"),
            (f"aauth:{'a' * 255}@agents.example", "a" * 255, None, "agents.example"),
            (f"aauth:agent@{'b' * 63}.example", "agent", None, f"{'b' * 63}.example"),
        ]
        for ident, expected_name, expected_disc, expected_domain in valid_cases:
            with self.subTest(ident=ident):
                self.assertTrue(is_valid_aauth_agent_id(ident))
                parsed = parse_aauth_agent_id(ident)
                assert parsed is not None
                self.assertEqual(parsed["name"], expected_name)
                self.assertEqual(parsed["discriminator"], expected_disc)
                self.assertEqual(parsed["domain"], expected_domain)

    def test_invalid_draft_00_identifiers_refused(self) -> None:
        invalid_cases = [
            "",
            "assistant@agents.realityengine.local",
            "https://agents.realityengine.local/assistant",
            "aauth:@agents.realityengine.local",
            "aauth:assistant@",
            "aauth:assistant",
            "aauth:assistant@Agents.RealityEngine.Local",
            "aauth:assistant@-agents.example",
            "aauth:assistant@agents-.example",
            "aauth:assistant@agents..example",
            "aauth:assistant@.agents.example",
            "aauth:assistant@agents.example.",
            "aauth:assistant@agents.example:8443",
            "aauth:assistant@agents.example/path",
            "aauth:+clone@agents.example",
            "aauth:agent+@agents.example",
            "aauth:agent+a+b@agents.example",
            "aauth:bad agent@agents.example",
            "aauth:agent@bad domain",
            "aauth:caf\u00e9@agents.example",
            f"aauth:{'a' * 256}@agents.example",
            f"aauth:{'a' * 250}+{'b' * 6}@agents.example",
            f"aauth:agent@{'b' * 64}.example",
        ]
        for ident in invalid_cases:
            with self.subTest(ident=ident):
                self.assertFalse(is_valid_aauth_agent_id(ident))
                self.assertIsNone(parse_aauth_agent_id(ident))


class AAuthAuditCorpusTests(unittest.TestCase):
    def _run_audit_on_copy(self, mutate_fn) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            target = tmp_root / SAMPLE_AGENT_MACHINE.name
            shutil.copyfile(SAMPLE_AGENT_MACHINE, target)
            doc = json.loads(target.read_text(encoding="utf-8"))
            mutate_fn(doc)
            target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
            return subprocess.run(
                [sys.executable, "scripts/audit-corpus.py", "--machines-root", str(tmp_root)],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
            )

    def test_audit_accepts_valid_aauth_agent_and_subagent(self) -> None:
        for ident in (
            "aauth:aquaculture-water-quality@agents.realityengine.local",
            "aauth:aquaculture-water-quality+clone-01@agents.realityengine.local",
        ):
            with self.subTest(aauthAgent=ident):
                res = self._run_audit_on_copy(
                    lambda d, i=ident: d["machine"]["metadata"]["agentBinding"].update(
                        {"aauthAgent": i, "agentDirectoryEntry": "aquaculture_water_quality_agent"}
                    )
                )
                # Single-machine temp dirs report domain-manifest count mismatches,
                # so verify the machine file itself produces zero audit errors.
                self.assertNotIn(f"ERROR {SAMPLE_AGENT_MACHINE.name}", res.stdout, res.stdout)
                self.assertNotIn("aauthAgent", res.stdout, res.stdout)
                self.assertNotIn("agentDirectoryEntry", res.stdout, res.stdout)

    def test_audit_rejects_invalid_aauth_agent(self) -> None:
        res = self._run_audit_on_copy(
            lambda d: d["machine"]["metadata"]["agentBinding"].update(
                {"aauthAgent": "aauth:bad@Uppercase.Example"}
            )
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("metadata.agentBinding.aauthAgent", res.stdout)

    def test_audit_rejects_null_or_empty_directory_entry(self) -> None:
        for bad_val in ("", None):
            with self.subTest(agentDirectoryEntry=bad_val):
                res = self._run_audit_on_copy(
                    lambda d, v=bad_val: d["machine"]["metadata"]["agentBinding"].update(
                        {"agentDirectoryEntry": v}
                    )
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn("metadata.agentBinding.agentDirectoryEntry", res.stdout)


class AgentProviderDirectoryResolutionTests(unittest.TestCase):
    def test_resolves_from_a2a_agents_map_with_domain_provider(self) -> None:
        binding = {
            "agent": "aquaculture_water_quality_agent",
            "aauthAgent": "aauth:aquaculture-water-quality@agents.realityengine.local",
        }
        directory = {
            "aauth": {
                "providers": {
                    "agents.realityengine.local": "https://lifecycle.local:8443/"
                }
            },
            "a2a": {
                "agents": {
                    "aquaculture_water_quality_agent": {
                        "agentCardUrl": "https://langchain.local:8510/.well-known/agent-card.json",
                        "aauthAgent": "aauth:aquaculture-water-quality@agents.realityengine.local",
                    }
                }
            },
        }
        resolved = resolve_agent_provider(binding, directory)
        self.assertEqual(resolved["directoryKey"], "aquaculture_water_quality_agent")
        self.assertEqual(resolved["aauthAgent"], "aauth:aquaculture-water-quality@agents.realityengine.local")
        self.assertEqual(resolved["agentDomain"], "agents.realityengine.local")
        self.assertFalse(resolved["isSubAgent"])
        self.assertEqual(resolved["agentProviderIssuer"], "https://lifecycle.local:8443")
        self.assertEqual(resolved["discoveryUrl"], "https://lifecycle.local:8443/.well-known/aauth-agent.json")
        # jwksUri is not synthesized when omitted; callers fetch discoveryUrl and read jwks_uri.
        self.assertIsNone(resolved["jwksUri"])
        self.assertEqual(resolved["agentCardUrl"], "https://langchain.local:8510/.well-known/agent-card.json")

    def test_resolves_from_a2a_agents_array_and_subagent_clone(self) -> None:
        binding = {
            "agent": "ifrs_reviewer_clone",
            "agentDirectoryEntry": "ifrs-reviewer",
            "aauthAgent": "aauth:ifrs-reviewer+clone-02@agents.realityengine.local",
        }
        directory = {
            "a2aAgents": [
                {
                    "agentId": "ifrs-reviewer",
                    "agentProvider": {
                        "issuer": "https://lifecycle.local:8443",
                        "jwksUri": "https://lifecycle.local:8443/.well-known/aauth-jwks.json",
                    },
                }
            ]
        }
        resolved = resolve_agent_provider(binding, directory)
        self.assertEqual(resolved["directoryKey"], "ifrs-reviewer")
        self.assertTrue(resolved["isSubAgent"])
        self.assertEqual(resolved["agentProviderIssuer"], "https://lifecycle.local:8443")
        self.assertEqual(resolved["jwksUri"], "https://lifecycle.local:8443/.well-known/aauth-jwks.json")

    def test_resolves_from_integrations_list_with_nested_a2a_block(self) -> None:
        binding = {
            "agent": "ifrs-workflow-agent",
        }
        directory = {
            "integrations": [
                {
                    "id": "ifrs-workflow-agent",
                    "type": "a2a",
                    "a2a": {
                        "url": "https://langchain.local:8510",
                        "aauth": {
                            "agent": "aauth:ifrs-workflow@agents.realityengine.local",
                            "issuer": "https://lifecycle.local:8443",
                        },
                    },
                }
            ]
        }
        resolved = resolve_agent_provider(binding, directory)
        self.assertEqual(resolved["aauthAgent"], "aauth:ifrs-workflow@agents.realityengine.local")
        self.assertEqual(resolved["agentProviderIssuer"], "https://lifecycle.local:8443")
        self.assertEqual(resolved["agentCardUrl"], "https://langchain.local:8510")

    def test_refuses_conflicting_aauth_agent_identifiers(self) -> None:
        binding = {
            "agent": "ag-1",
            "aauthAgent": "aauth:one@agents.realityengine.local",
        }
        directory = {
            "a2a": {
                "agents": {
                    "ag-1": {
                        "aauthAgent": "aauth:two@agents.realityengine.local",
                        "agentProvider": "https://lifecycle.local:8443",
                    }
                }
            }
        }
        with self.assertRaisesRegex(AgentProviderResolutionError, "conflicting aauthAgent"):
            resolve_agent_provider(binding, directory)

    def test_refuses_missing_directory_entry_or_missing_provider(self) -> None:
        with self.assertRaisesRegex(AgentProviderResolutionError, "not found"):
            resolve_agent_provider(
                {
                    "agent": "ag-1",
                    "agentDirectoryEntry": "does-not-exist",
                    "aauthAgent": "aauth:ag-1@agents.realityengine.local",
                },
                {"a2a": {"agents": {}}},
            )

        with self.assertRaisesRegex(AgentProviderResolutionError, "no Agent Provider"):
            resolve_agent_provider(
                {
                    "agent": "ag-1",
                    "aauthAgent": "aauth:ag-1@unknown.domain",
                },
                {"a2a": {"agents": {"ag-1": {}}}},
            )

    def test_refuses_non_https_provider_and_embedded_credentials(self) -> None:
        with self.assertRaisesRegex(AgentProviderResolutionError, "https"):
            resolve_agent_provider(
                {
                    "agent": "ag-1",
                    "aauthAgent": "aauth:ag-1@agents.realityengine.local",
                },
                {
                    "a2a": {
                        "agents": {
                            "ag-1": {"agentProvider": "ftp://lifecycle.local:8443"}
                        }
                    }
                },
            )

        with self.assertRaisesRegex(AgentProviderResolutionError, "static credential"):
            resolve_agent_provider(
                {
                    "agent": "ag-1",
                    "aauthAgent": "aauth:ag-1@agents.realityengine.local",
                    "bearerToken": "secret",
                },
                {
                    "a2a": {
                        "agents": {
                            "ag-1": {"agentProvider": "https://lifecycle.local:8443"}
                        }
                    }
                },
            )

        # JWK private key member `d` (with `kty`) is refused, while an unrelated `d` field is allowed.
        with self.assertRaisesRegex(AgentProviderResolutionError, "static credential"):
            resolve_agent_provider(
                {
                    "agent": "ag-1",
                    "aauthAgent": "aauth:ag-1@agents.realityengine.local",
                },
                {
                    "a2a": {
                        "agents": {
                            "ag-1": {
                                "agentProvider": "https://lifecycle.local:8443",
                                "jwk": {"kty": "OKP", "crv": "Ed25519", "d": "private-material"},
                            }
                        }
                    }
                },
            )

        ok_with_non_jwk_d = resolve_agent_provider(
            {
                "agent": "ag-1",
                "aauthAgent": "aauth:ag-1@agents.realityengine.local",
            },
            {
                "a2a": {
                    "agents": {
                        "ag-1": {
                            "agentProvider": "https://lifecycle.local:8443",
                            "meta": {"d": "non-jwk-metadata"},
                        }
                    }
                }
            },
        )
        self.assertEqual(ok_with_non_jwk_d["agentProviderIssuer"], "https://lifecycle.local:8443")

    def test_cli_resolves_machine_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            machine_path = tmp_dir / "machine.json"
            doc = json.loads(SAMPLE_AGENT_MACHINE.read_text(encoding="utf-8"))
            doc["machine"]["metadata"]["agentBinding"]["aauthAgent"] = (
                "aauth:aquaculture-water-quality@agents.realityengine.local"
            )
            machine_path.write_text(json.dumps(doc), encoding="utf-8")

            directory_path = tmp_dir / "integrations.json"
            directory_path.write_text(
                json.dumps(
                    {
                        "aauth": {
                            "providers": {
                                "agents.realityengine.local": "https://lifecycle.local:8443"
                            }
                        },
                        "a2a": {
                            "agents": {
                                "aquaculture_water_quality_agent": {
                                    "agentCardUrl": "https://langchain.local:8510/.well-known/agent-card.json"
                                }
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )

            res = subprocess.run(
                [
                    sys.executable,
                    "scripts/resolve_agent_provider.py",
                    "--machine",
                    str(machine_path),
                    "--directory",
                    str(directory_path),
                ],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            self.assertEqual(out["agentProviderIssuer"], "https://lifecycle.local:8443")
            self.assertEqual(out["aauthAgent"], "aauth:aquaculture-water-quality@agents.realityengine.local")


if __name__ == "__main__":
    unittest.main()
