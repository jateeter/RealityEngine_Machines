#!/usr/bin/env python3
"""Reviewed DOMAIN_INTEGRATION_RUNNER gate for ai-governance-regime admission.

Contract (docs/DOMAIN_APPROVAL_WORKFLOW.md & scripts/domain-approval/scope.py):
  domain_integration_gate.py /abs/request.json /abs/scope-output-directory

Receives RE_REGISTRY_URL and real scope context. Runs the full native static
verification suite for ai-governance-regime (machines, 39 acceptance cases,
33 SHACL shapes + 22 JSON schemas, asset catalog, requirements, families, and
package integrity), verifies 5-of-5 voter health and loaded machine inventory
on the live registry, and when ai-governance-regime machines are in scope,
verifies 5-of-5 live quiet-step OSRE parity plus a live 5-of-5 GOV-R25 s_safe
fail-safe round-trip (cleaned up before returning).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

MACHINES_REPO = Path(__file__).resolve().parents[4]
GOV_TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(MACHINES_REPO / "scripts"))
from engine_tls import lane_context  # noqa: E402
from voting_set import VOTING_RUNTIMES  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def http_json(url: str, ctx, method: str = "GET", body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else None)


def run_tool(script: Path, python_bin: str = "python3") -> dict:
    proc = subprocess.run(
        [python_bin, str(script)],
        cwd=str(MACHINES_REPO),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"{script.name} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
        )
    return {
        "script": str(script.relative_to(MACHINES_REPO)),
        "exitCode": proc.returncode,
        "summaryLines": [line for line in proc.stdout.strip().splitlines() if line.strip()],
    }


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: domain_integration_gate.py <request.json> <output-dir>", file=sys.stderr)
        return 2
    req_path = Path(sys.argv[1]).resolve()
    out_dir = Path(sys.argv[2]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    request = json.loads(req_path.read_text(encoding="utf-8"))

    reg_url = os.environ.get("RE_REGISTRY_URL", "").strip()
    if not reg_url:
        raise RuntimeError("RE_REGISTRY_URL is required by domain_integration_gate.py")
    ctx = lane_context()

    shacl_python = os.environ.get("PYSHACL_PYTHON", "python3").strip() or "python3"

    # 1. Native static verification suite (always runs; never skipped).
    static_checks = [
        run_tool(GOV_TOOLS / "verify_machines.py"),
        run_tool(GOV_TOOLS / "verify_acceptance.py"),
        run_tool(GOV_TOOLS / "verify_contracts.py", python_bin=shacl_python),
        run_tool(GOV_TOOLS / "verify_assets.py"),
        run_tool(GOV_TOOLS / "verify_requirements.py"),
        run_tool(GOV_TOOLS / "verify_families.py"),
        run_tool(GOV_TOOLS / "verify_package.py"),
    ]

    # 2. Live 5-of-5 voter health and machine-inventory verification against RE_REGISTRY_URL.
    st, reg = http_json(reg_url, ctx)
    if st != 200 or not isinstance(reg, dict) or not reg.get("instances"):
        raise RuntimeError(f"failed to read live instance registry {reg_url}: status={st}")

    by_runtime: dict[str, dict] = {}
    for inst in reg["instances"]:
        rt = inst.get("runtime")
        if rt in VOTING_RUNTIMES and rt not in by_runtime:
            by_runtime[rt] = inst
    missing = [rt for rt in VOTING_RUNTIMES if rt not in by_runtime]
    if missing:
        raise RuntimeError(f"missing voting runtime(s) in {reg_url}: {missing}")

    tested_gov = sorted(
        rel for rel in request.get("testedMachines", {})
        if rel.startswith("domains/ai-governance-regime/")
    )
    expected_gov_names: set[str] = set()
    gov00_doc = None
    for rel in tested_gov:
        doc = json.loads((MACHINES_REPO / "machines" / rel).read_text(encoding="utf-8"))
        name = doc["machine"]["name"]
        expected_gov_names.add(name)
        if name == "GOV00_governance-verdict-aggregator":
            gov00_doc = doc["machine"]

    voter_observations = {}
    for rt in VOTING_RUNTIMES:
        inst = by_runtime[rt]
        re_url = inst["re_url"].rstrip("/")
        hst, hbody = http_json(f"{re_url}/api/health", ctx)
        if hst != 200:
            raise RuntimeError(f"{rt} health check failed: {hst}")
        mst, mbody = http_json(f"{re_url}/api/machines", ctx)
        if mst != 200:
            raise RuntimeError(f"{rt} /api/machines failed: {mst}")
        loaded_names = {
            m.get("name") for m in (mbody.get("machines") if isinstance(mbody, dict) else mbody or [])
            if isinstance(m, dict) and m.get("name")
        }
        missing_gov = sorted(expected_gov_names - loaded_names)
        if missing_gov:
            raise RuntimeError(f"{rt} missing ai-governance-regime machines in scope {request['scope']}: {missing_gov}")
        voter_observations[rt] = {
            "id": inst.get("id"),
            "re_url": re_url,
            "health": hbody.get("status") if isinstance(hbody, dict) else "ok",
            "loadedMachineCount": len(loaded_names),
            "aiGovernanceRegimeLoadedCount": len(expected_gov_names),
        }

    # 3. Live 5-of-5 perception parity & GOV-R25 s_safe check when in scope.
    live_scope_check: dict
    if tested_gov:
        osre_by_voter = {}
        for rt in VOTING_RUNTIMES:
            re_url = by_runtime[rt]["re_url"].rstrip("/")
            rst, _ = http_json(f"{re_url}/api/engine/reset", ctx, method="POST", body={})
            if rst != 200:
                raise RuntimeError(f"{rt} reset failed: {rst}")
            pst, _ = http_json(f"{re_url}/api/perceive", ctx, method="POST", body={"vector": [0.0]})
            if pst != 200:
                raise RuntimeError(f"{rt} perceive failed: {pst}")
            gst, pair = http_json(f"{re_url}/api/engine/steps/0/pair", ctx)
            if gst != 200:
                raise RuntimeError(f"{rt} step 0 pair failed: {gst}")
            gov_cells = {
                c["index"]: c["value"]
                for c in pair["osre"]["nonZero"]
                if 19456 <= c["index"] <= 19925
            }
            osre_by_voter[rt] = gov_cells
            http_json(f"{re_url}/api/engine/reset", ctx, method="POST", body={})
        ref = osre_by_voter[VOTING_RUNTIMES[0]]
        for rt in VOTING_RUNTIMES[1:]:
            if osre_by_voter[rt] != ref:
                raise RuntimeError(
                    f"5-of-5 ai-governance-regime quiet-step OSRE mismatch: "
                    f"{rt}={osre_by_voter[rt]} vs {VOTING_RUNTIMES[0]}={ref}"
                )

        failsafe_check = None
        if gov00_doc is not None:
            out_off = gov00_doc["perceptualMapping"]["output"]["offset"]
            fs_meta = gov00_doc["metadata"]["failSafeVector"]
            verdict_order = ["HALT_PROMOTION", "REVOKE_EPOCH", "PERMIT_DEPLOY", "TRIGGER_INCIDENT"]
            fs_vec = {str(out_off + i): float(fs_meta[k]) for i, k in enumerate(verdict_order)}
            expected_nonzero = {
                out_off + i: float(fs_meta[k])
                for i, k in enumerate(verdict_order)
                if float(fs_meta[k]) != 0.0
            }
            fs_by_voter = {}
            for rt in VOTING_RUNTIMES:
                re_url = by_runtime[rt]["re_url"].rstrip("/")
                try:
                    http_json(f"{re_url}/api/engine/reset", ctx, method="POST", body={})
                    st_put, _ = http_json(
                        f"{re_url}/api/engine/failsafe",
                        ctx,
                        method="PUT",
                        body={"failSafeVector": fs_vec, "triggerCells": []},
                    )
                    if st_put != 200:
                        raise RuntimeError(f"{rt} PUT /api/engine/failsafe failed: {st_put}")
                    st_act, act_body = http_json(
                        f"{re_url}/api/engine/failsafe/activate",
                        ctx,
                        method="POST",
                        body={"reason": "admission-gate-gov-r25"},
                    )
                    if st_act != 200 or not act_body.get("active"):
                        raise RuntimeError(f"{rt} POST /api/engine/failsafe/activate failed: {st_act} {act_body}")
                    st_p, _ = http_json(f"{re_url}/api/perceive", ctx, method="POST", body={"vector": [0.0]})
                    if st_p != 200:
                        raise RuntimeError(f"{rt} failsafe perceive failed: {st_p}")
                    st_g, pair = http_json(f"{re_url}/api/engine/steps/0/pair", ctx)
                    if st_g != 200:
                        raise RuntimeError(f"{rt} failsafe step 0 pair failed: {st_g}")
                    got = {
                        c["index"]: c["value"]
                        for c in pair["osre"]["nonZero"]
                        if out_off <= c["index"] < out_off + 4
                    }
                    if got != expected_nonzero:
                        raise RuntimeError(
                            f"{rt} GOV-R25 s_safe mismatch: got {got}, expected {expected_nonzero}"
                        )
                    fs_by_voter[rt] = got
                finally:
                    # Always restore unconfigured default state before CES recording.
                    http_json(
                        f"{re_url}/api/engine/failsafe",
                        ctx,
                        method="PUT",
                        body={"failSafeVector": {}, "triggerCells": []},
                    )
                    http_json(f"{re_url}/api/engine/reset", ctx, method="POST", body={})
            failsafe_check = {
                "contract": "GOV-R25 (s_safe domain fail-safe vector)",
                "agreement": "5-of-5-identical",
                "assertedVerdictCells": expected_nonzero,
                "restoredClean": True,
            }

        live_scope_check = {
            "scopeApplicability": "in-scope-live-5of5-verified",
            "aiGovernanceRegimeMachinesInScope": len(tested_gov),
            "quietStepOsreAgreement": "5-of-5-identical",
            "quietStepBandNonZero": ref,
            "govR25FailSafeCheck": failsafe_check,
        }
    else:
        live_scope_check = {
            "scopeApplicability": "peer-scope-static-acceptance-plus-voter-health",
            "inapplicableReason": (
                f"Scope {request['scope']!r} contains no ai-governance-regime machines; executed the full "
                "ai-governance-regime native static verification suite (machines, 39 acceptance cases, "
                "33 SHACL shapes + 22 schemas, assets, requirements, families, package) and verified "
                "5-of-5 live voter health on the booted scope."
            ),
        }

    report = {
        "schemaVersion": "1.0.0",
        "recordedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "domain": request.get("domain"),
        "scope": request.get("scope"),
        "candidateCommit": request.get("candidateCommit"),
        "instanceRegistryURL": reg_url,
        "result": "PASS",
        "staticAcceptance": static_checks,
        "voters": voter_observations,
        "liveScopeCheck": live_scope_check,
        "limits": [
            "ai-governance-regime v1.0.0 validates deterministic CES recognition, 39 acceptance cases, 33 SHACL shapes, 22 JSON schemas, and live 5-of-5 GOV-R25 s_safe containment; human approval quorums and downstream A2A agent execution remain governed by lifecycle continuations (T15).",
        ],
    }
    report_path = out_dir / "integration-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    integration = {
        "result": "PASS",
        "artifacts": [
            {"path": report_path.name, "sha256": sha256_file(report_path)},
        ],
    }
    (out_dir / "integration.json").write_text(json.dumps(integration, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        raise SystemExit(1)
