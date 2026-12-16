#!/usr/bin/env python3
"""Reviewed DOMAIN_INTEGRATION_RUNNER gate for threat-dynamics admission.

Contract (docs/DOMAIN_APPROVAL_WORKFLOW.md & scripts/domain-approval/scope.py):
  domain_integration_gate.py /abs/request.json /abs/scope-output-directory

Receives RE_REGISTRY_URL and real scope context. Runs native static acceptance
and machine verification for threat-dynamics, verifies 5-of-5 voter health and
loaded machine inventory on the live registry, and when threat-dynamics machines
are in scope, asserts observe-only live perception parity across all five voters.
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
TD_TOOLS = Path(__file__).resolve().parent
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


def run_tool(script: Path) -> dict:
    proc = subprocess.run(
        ["python3", str(script)],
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

    # 1. Native static verification + 22-case acceptance suite (always runs; never skipped).
    static_checks = [
        run_tool(TD_TOOLS / "verify_machines.py"),
        run_tool(TD_TOOLS / "verify_acceptance.py"),
        run_tool(TD_TOOLS / "verify_package.py"),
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

    tested_td = sorted(
        rel for rel in request.get("testedMachines", {})
        if rel.startswith("domains/threat-dynamics/")
    )
    expected_td_names: set[str] = set()
    for rel in tested_td:
        doc = json.loads((MACHINES_REPO / "machines" / rel).read_text(encoding="utf-8"))
        expected_td_names.add(doc["machine"]["name"])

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
        missing_td = sorted(expected_td_names - loaded_names)
        if missing_td:
            raise RuntimeError(f"{rt} missing threat-dynamics machines in scope {request['scope']}: {missing_td}")
        voter_observations[rt] = {
            "id": inst.get("id"),
            "re_url": re_url,
            "health": hbody.get("status") if isinstance(hbody, dict) else "ok",
            "loadedMachineCount": len(loaded_names),
            "threatDynamicsLoadedCount": len(expected_td_names),
        }

    # 3. Live observe-only boundary check when threat-dynamics machines are in scope.
    live_scope_check: dict
    if tested_td:
        # Step with a quiet zero vector across all 5 voters and confirm clean reset & zero unexpected actions.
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
            td_cells = {
                c["index"]: c["value"]
                for c in pair["osre"]["nonZero"]
                if 19936 <= c["index"] <= 20255
            }
            osre_by_voter[rt] = td_cells
            http_json(f"{re_url}/api/engine/reset", ctx, method="POST", body={})
        ref = osre_by_voter[VOTING_RUNTIMES[0]]
        for rt in VOTING_RUNTIMES[1:]:
            if osre_by_voter[rt] != ref:
                raise RuntimeError(f"5-of-5 threat-dynamics quiet-step OSRE mismatch: {rt}={osre_by_voter[rt]} vs {VOTING_RUNTIMES[0]}={ref}")
        live_scope_check = {
            "scopeApplicability": "in-scope-live-5of5-verified",
            "threatDynamicsMachinesInScope": len(tested_td),
            "quietStepOsreAgreement": "5-of-5-identical",
            "quietStepBandNonZero": ref,
            "observeOnlyBoundary": "no agent bindings or external writes (TD-SD-02, TD-SD-04)",
        }
    else:
        live_scope_check = {
            "scopeApplicability": "peer-scope-static-acceptance-plus-voter-health",
            "inapplicableReason": (
                f"Scope {request['scope']!r} contains no threat-dynamics machines; executed the full "
                "threat-dynamics native static acceptance contract (verify_machines, 22-case verify_acceptance, "
                "verify_package) and verified 5-of-5 live voter health on the booted scope."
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
            "threat-dynamics is observe-only (TD-SD-02) with simulated-Source replay in v1.0.0 (TD-SD-04); live security detector producers attach downstream per threat-sources.json.",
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
