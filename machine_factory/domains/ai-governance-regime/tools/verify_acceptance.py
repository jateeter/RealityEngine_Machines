#!/usr/bin/env python3
"""Verify Step 8 deterministic synthetic acceptance suite for ai-governance-regime.

    python3 tools/verify_acceptance.py
    python3 tools/verify_acceptance.py --self-test-mutations
"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
ACC_PATH = PKG / "acceptance" / "acceptance-cases.json"
TD_SOURCES = PKG.parent / "threat-dynamics" / "threat-sources.json"
ALL_WORKFLOWS = {"W1", "W2", "W3", "W4", "W5", "W6", "W7"}


def load_bm():
    spec = importlib.util.spec_from_file_location("aigov_build_machines", PKG / "tools" / "build_machines.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def validate(acc: dict, machines: dict[str, dict], gov_sources: dict, td_sources: dict, bm) -> list[str]:
    errors: list[str] = []
    if acc.get("domain") != "ai-governance-regime":
        errors.append("domain must be ai-governance-regime")
    if "5-of-5" not in (acc.get("quorumPolicy") or ""):
        errors.append("quorumPolicy must cite 5-of-5 (GOV-SD-34)")

    cases = acc.get("cases", [])
    seen_ids: set[str] = set()
    covered_machines: set[str] = set()
    covered_workflows: set[str] = set()

    for c in cases:
        cid = c["id"]
        if cid in seen_ids:
            errors.append(f"duplicate case id {cid}")
        seen_ids.add(cid)
        mid = c["machineId"]
        m = machines.get(mid)
        if not m:
            errors.append(f"{cid}: unknown machine {mid}")
            continue
        covered_machines.add(mid)
        covered_workflows.add(c.get("workflow", ""))
        labels = bm.VERDICTS if mid == "GOV00_governance-verdict-aggregator" else bm.OUTPUTS
        trace = bm.run(m["sequences"], c["inputSteps"])
        got = [t or [0.0] * len(labels) for t in trace]
        if got != c["expectedOutputsByStep"]:
            errors.append(f"{cid}: replay output mismatch")
        if got[-1] != c["expectedFinalOutput"]:
            errors.append(f"{cid}: expectedFinalOutput mismatch")
        seen = {labels[i] for step_vec in got for i, val in enumerate(step_vec) if val}
        for req_out in c["expects"]["asserts"]:
            if req_out not in seen:
                errors.append(f"{cid}: required output {req_out} never asserted")
        for bad_out in c["expects"]["never"]:
            if bad_out in seen:
                errors.append(f"{cid}: forbidden output {bad_out} asserted")

    if covered_machines != set(machines):
        errors.append(f"machines uncovered by acceptance suite: {sorted(set(machines) - covered_machines)}")
    if covered_workflows != ALL_WORKFLOWS:
        errors.append(f"workflows uncovered by acceptance suite: {sorted(ALL_WORKFLOWS - covered_workflows)}")

    # Published lanes agree with both governance-sources.json and threat-dynamics/threat-sources.json
    gov_by_sig = {s["signal"]: s for s in gov_sources["signals"]}
    td_by_sig = {l["signal"]: l for l in td_sources["publishedLanes"]}
    for lc in acc.get("publishedLaneChecks", []):
        sig = lc["signal"]
        gs = gov_by_sig.get(sig)
        td = td_by_sig.get(sig)
        if not gs or not td:
            errors.append(f"published lane {sig} missing in source manifests")
        elif gs["consumers"] != lc["governanceConsumers"] or td["governanceConsumers"] != lc["governanceConsumers"]:
            errors.append(f"published lane {sig} consumer cells drifted from peer manifests")

    # Contract fixtures presence
    cf = acc.get("contractFixtures") or {}
    guard = PKG / "acceptance" / "contract-fixtures" / str(cf.get("fiveVoterGuardFixture") or "")
    if not guard.is_file():
        errors.append(f"missing 5-of-5 parity guard fixture: {guard.name}")

    return errors


def self_test_mutations(acc: dict, machines: dict[str, dict], gov_sources: dict, td_sources: dict, bm) -> list[str]:
    cases = []

    a1 = copy.deepcopy(acc)
    a1["cases"][0]["expectedFinalOutput"] = [0.0] * len(a1["cases"][0]["expectedFinalOutput"])
    cases.append(("corrupted-final-output", a1))

    a2 = copy.deepcopy(acc)
    a2["cases"][0]["expects"]["never"].append(a2["cases"][0]["expects"]["asserts"][0])
    cases.append(("forbidden-output-asserted", a2))

    a3 = copy.deepcopy(acc)
    a3["cases"] = [c for c in a3["cases"] if c["machineId"] != "GOV14_periodic-recertification-timer"]
    cases.append(("dropped-workflow-and-machine-coverage", a3))

    a4 = copy.deepcopy(acc)
    a4["publishedLaneChecks"][0]["governanceConsumers"][0]["cell"] = 16974
    cases.append(("stale-pre-relocation-lane-cell", a4))

    a5 = copy.deepcopy(acc)
    a5["quorumPolicy"] = "3-of-3-unanimous"
    cases.append(("regressed-3of3-quorum-policy", a5))

    missed: list[str] = []
    for name, bad_acc in cases:
        errs = validate(bad_acc, machines, gov_sources, td_sources, bm)
        if not errs:
            missed.append(f"mutation {name} was NOT caught")
        else:
            print(f"mutation caught [{name}]: {errs[0]}")
    return missed


def main() -> int:
    run_mutations = "--self-test-mutations" in sys.argv[1:]
    failures: list[str] = []
    bm = load_bm()

    b = subprocess.run([sys.executable, str(PKG / "tools" / "build_acceptance.py"), "--check"], capture_output=True, text=True)
    if b.stdout.strip():
        print(b.stdout.strip().splitlines()[-1])
    if b.returncode:
        failures.append("acceptance/acceptance-cases.json is not the builder's output")

    acc = json.loads(ACC_PATH.read_text())
    machines = {json.loads(p.read_text())["machine"]["id"]: json.loads(p.read_text())["machine"]
                for p in sorted((PKG / "machines").glob("*.json"))}
    gov_sources = json.loads((PKG / "governance-sources.json").read_text())
    td_sources = json.loads(TD_SOURCES.read_text())

    failures += validate(acc, machines, gov_sources, td_sources, bm)
    if run_mutations:
        failures += self_test_mutations(acc, machines, gov_sources, td_sources, bm)

    c = acc["counts"]
    print(f"acceptance: {c['cases']} cases ({c['positive']} positive, {c['negative']} negative, {c['boundary']} boundary); "
          f"{c['machinesCovered']} machines, {c['workflowsCovered']} workflows, {c['publishedLanesChecked']} published lanes verified")
    for line in failures:
        print(f"FAIL: {line}")
    print("PASS" if not failures else f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
