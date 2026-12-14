#!/usr/bin/env python3
"""Verify Step 6 families/, runbooks/ and runbook-resolution.json for threat-dynamics.

    python3 tools/verify_families.py
    python3 tools/verify_families.py --self-test-mutations
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
FAM_DIR = PKG / "families"
RES_PATH = PKG / "runbook-resolution.json"
FORBIDDEN_WORDS = ("HALT_PROMOTION", "REVOKE_EPOCH", "PERMIT_DEPLOY", "TRIGGER_INCIDENT")


def validate(res: dict, families: dict[str, dict], runbooks: dict[str, str], machines: dict[str, dict]) -> list[str]:
    errors: list[str] = []

    if res.get("domain") != "threat-dynamics":
        errors.append("runbook-resolution.json domain must be threat-dynamics")
    if res.get("observeOnly") is not True:
        errors.append("runbook-resolution.json must declare observeOnly=true (TD-SD-02)")

    res_by_ref = {}
    covered_machines: set[str] = set()
    for entry in res.get("resolutions", []):
        ref = entry["runbookRef"]
        if ref in res_by_ref:
            errors.append(f"duplicate runbookRef {ref}")
        res_by_ref[ref] = entry
        fid = entry["familyId"]
        if fid not in families:
            errors.append(f"resolution {fid}: family JSON missing")
            continue
        fam = families[fid]
        if fam.get("observeOnly") is not True or fam.get("decides") is not False:
            errors.append(f"{fid}: must stay observeOnly=true and decides=false (TD-SD-02)")
        if fam.get("agentIds"):
            errors.append(f"{fid}: threat-dynamics must not bind agents (TD-SD-02)")
        if not fam.get("ownerName") or not fam.get("reviewerName") or fam["ownerName"] == fam["reviewerName"]:
            errors.append(f"{fid}: ownerName and reviewerName must be non-empty and distinct")
        rb_path = fam.get("runbookPath")
        if rb_path not in runbooks:
            errors.append(f"{fid}: runbook file {rb_path} missing")
        else:
            rb_text = runbooks[rb_path]
            if ref not in rb_text:
                errors.append(f"{fid}: runbook {rb_path} does not cite its URN {ref}")
            for w in FORBIDDEN_WORDS:
                if w in rb_text:
                    errors.append(f"{fid}: runbook {rb_path} mentions forbidden decision output {w}")
        for mid in fam.get("machineIds", []):
            if mid not in machines:
                errors.append(f"{fid}: references unknown machine {mid}")
            else:
                covered_machines.add(mid)
                m = machines[mid]
                if m["metadata"]["governance"]["runbook"] != ref:
                    errors.append(f"{fid}: machine {mid} runbook URN disagrees with family {ref}")

    if covered_machines != set(machines):
        errors.append(f"family machine coverage mismatch: missing={sorted(set(machines) - covered_machines)}")

    # Every machine's governance.runbook must resolve
    for mid, m in machines.items():
        ref = m["metadata"]["governance"]["runbook"]
        if ref not in res_by_ref:
            errors.append(f"{mid}: governance.runbook {ref} does not resolve in runbook-resolution.json")

    return errors


def self_test_mutations(res: dict, families: dict[str, dict], runbooks: dict[str, str], machines: dict[str, dict]) -> list[str]:
    cases = []

    f1 = copy.deepcopy(families)
    first_fid = sorted(f1)[0]
    f1[first_fid]["agentIds"] = ["illegal-agent"]
    cases.append(("agent-bound-in-observe-only-domain", res, f1, runbooks))

    f2 = copy.deepcopy(families)
    f2[first_fid]["reviewerName"] = f2[first_fid]["ownerName"]
    cases.append(("owner-equals-reviewer", res, f2, runbooks))

    r3 = copy.deepcopy(res)
    r3["resolutions"].pop()
    cases.append(("missing-runbook-resolution", r3, families, runbooks))

    rb4 = copy.deepcopy(runbooks)
    first_rb = sorted(rb4)[0]
    rb4[first_rb] += "\nExecute HALT_PROMOTION directly.\n"
    cases.append(("decision-output-in-runbook", res, families, rb4))

    f5 = copy.deepcopy(families)
    f5[first_fid]["observeOnly"] = False
    cases.append(("observe-only-cleared", res, f5, runbooks))

    missed: list[str] = []
    for name, b_res, b_fams, b_rbs in cases:
        errs = validate(b_res, b_fams, b_rbs, machines)
        if not errs:
            missed.append(f"mutation {name} was NOT caught")
        else:
            print(f"mutation caught [{name}]: {errs[0]}")
    return missed


def main() -> int:
    run_mutations = "--self-test-mutations" in sys.argv[1:]
    failures: list[str] = []

    b = subprocess.run([sys.executable, str(PKG / "tools" / "build_families.py"), "--check"], capture_output=True, text=True)
    if b.stdout.strip():
        print(b.stdout.strip().splitlines()[-1])
    if b.returncode:
        failures.append("families/, runbooks/ or runbook-resolution.json is not the builder's output")

    res = json.loads(RES_PATH.read_text())
    families = {p.stem: json.loads(p.read_text()) for p in sorted(FAM_DIR.glob("*.json"))}
    runbooks = {f"runbooks/{p.name}": p.read_text() for p in sorted((PKG / "runbooks").glob("*.md"))}
    machines = {json.loads(p.read_text())["machine"]["id"]: json.loads(p.read_text())["machine"]
                for p in sorted((PKG / "machines").glob("*.json"))}

    failures += validate(res, families, runbooks, machines)
    if run_mutations:
        failures += self_test_mutations(res, families, runbooks, machines)

    print(f"families: {len(families)} families, {len(runbooks)} runbooks, {len(machines)} machines resolved")
    for line in failures:
        print(f"FAIL: {line}")
    print("PASS" if not failures else f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
