#!/usr/bin/env python3
"""Verify Step 6 accountable governance families, runbooks and resolution index, offline.

    python3 tools/verify_families.py
    python3 tools/verify_families.py --self-test-mutations

Checks families/*.json, runbooks/*.md and runbook-resolution.json:
  * build      - byte-identical to tools/build_families.py output;
  * coverage   - all 7 workflows (W1-W7), all 18 machines (GOV00-GOV17), all 16
                 agent behaviors, and all 21 catalogued asset types covered;
  * ownership  - every asset type has exactly one accountable family; every family
                 declares ownerName != reviewerName (T15);
  * links      - every runbookPath exists, every controlId exists in
                 source-requirements.json, every schema/template path exists;
  * guardrails - W2 enforces PROVEN-RULE-SET vs provisional CANDIDATE-RULE-SET
                 (GOV-SD-32) and W6 documents reflexive anti-deadlock break-glass.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def load_builder():
    spec = importlib.util.spec_from_file_location("build_families", PKG / "tools" / "build_families.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_state(families: dict[str, dict], runbooks: dict[str, str], resolution: dict) -> list[str]:
    errors: list[str] = []
    fail = errors.append

    wf_doc = json.loads((PKG / "agentic-workflow-contract.json").read_text())
    cat_doc = json.loads((PKG / "document-asset-catalog.json").read_text())
    req_doc = json.loads((PKG / "source-requirements.json").read_text())

    want_wfs = {w["id"] for w in wf_doc["workflows"]}
    want_machines = {p.stem for p in (PKG / "machines").glob("*.json")}
    want_agents = {json.loads(p.read_text())["behaviorId"] for p in (PKG / "agent-candidates" / "ai-governance-regime").glob("*.agent.json")}
    want_assets = {t["assetTypeId"] for t in cat_doc["assetTypes"]}
    valid_ctls = {c["id"] for c in req_doc["controls"]}

    got_wfs = set()
    got_machines = set()
    got_agents = set()
    asset_owners: dict[str, str] = {}

    for fid, fam in families.items():
        wid = fam["workflowId"]
        if wid in got_wfs:
            fail(f"workflows: duplicate family for {wid}")
        got_wfs.add(wid)
        if fam["ownerName"] == fam["reviewerName"]:
            fail(f"t15: {fid} has ownerName == reviewerName ({fam['ownerName']})")
        if fid not in runbooks or not runbooks[fid].strip():
            fail(f"runbooks: missing runbook for {fid}")
        bad_m = set(fam["machineIds"]) - want_machines
        if bad_m:
            fail(f"machines: {fid} names unknown machine(s) {sorted(bad_m)}")
        bad_a = set(fam["agentIds"]) - want_agents
        if bad_a:
            fail(f"agents: {fid} names unknown agent(s) {sorted(bad_a)}")
        bad_c = set(fam["controlIds"]) - valid_ctls
        if bad_c:
            fail(f"controls: {fid} names unknown control(s) {sorted(bad_c)}")
        got_machines.update(fam["machineIds"])
        got_agents.update(fam["agentIds"])
        for aid in fam["accountableAssetTypeIds"]:
            if aid not in want_assets:
                fail(f"assets: {fid} names unknown asset {aid}")
            elif aid in asset_owners:
                fail(f"assets: {aid} owned by both {asset_owners[aid]} and {fid}")
            else:
                asset_owners[aid] = fid
        for aw in fam.get("assetWorkflows", []):
            for k in ("schemaPath", "templatePath"):
                if not (PKG / aw[k]).is_file():
                    fail(f"paths: {fid} {aw['assetTypeId']} missing {aw[k]}")

    if got_wfs != want_wfs:
        fail(f"workflows: mismatch (missing={sorted(want_wfs - got_wfs)}, extra={sorted(got_wfs - want_wfs)})")
    if got_machines != want_machines:
        fail(f"machines: uncovered={sorted(want_machines - got_machines)}")
    if got_agents != want_agents:
        fail(f"agents: uncovered={sorted(want_agents - got_agents)}")
    if set(asset_owners) != want_assets:
        fail(f"assets: uncovered={sorted(want_assets - set(asset_owners))}")

    # W2 & W6 specific governance guardrails
    w2_text = runbooks.get("aigov_w2_rule_epoch_promotion", "")
    if "PROVEN-RULE-SET" not in w2_text or "CANDIDATE-RULE-SET" not in w2_text:
        fail("guardrails: W2 runbook must distinguish PROVEN-RULE-SET from provisional CANDIDATE-RULE-SET (GOV-SD-32)")
    w6_text = runbooks.get("aigov_w6_hardening_emergency", "")
    if "break-glass" not in w6_text.lower() or "anti-deadlock" not in w6_text.lower():
        fail("guardrails: W6 runbook must document reflexive anti-deadlock break-glass recovery")

    # Resolution index parity
    if set(resolution.get("byWorkflow", {})) != want_wfs:
        fail("resolution: byWorkflow mismatch")
    if set(resolution.get("byMachine", {})) != want_machines:
        fail("resolution: byMachine mismatch")
    if set(resolution.get("byAgent", {})) != want_agents:
        fail("resolution: byAgent mismatch")
    if resolution.get("byAssetType", {}) != asset_owners:
        fail("resolution: byAssetType differs from family ownership")

    return errors


def self_test_mutations(families: dict[str, dict], runbooks: dict[str, str], resolution: dict) -> int:
    cases = [
        ("workflow family dropped", lambda f, r, idx: f.pop("aigov_w7_recertification")),
        ("self-review owner == reviewer (T15)", lambda f, r, idx: f["aigov_w1_domain_admission"].update(reviewerName=f["aigov_w1_domain_admission"]["ownerName"])),
        ("asset type dropped from ownership", lambda f, r, idx: f["aigov_w4_egress_transparency"]["accountableAssetTypeIds"].pop()),
        ("W2 proven-vs-provisional guardrail removed", lambda f, r, idx: r.update(aigov_w2_rule_epoch_promotion="# empty\n")),
        ("W6 anti-deadlock guardrail removed", lambda f, r, idx: r.update(aigov_w6_hardening_emergency="# empty\n")),
    ]
    missed = []
    for label, mutate in cases:
        f2, r2, idx2 = copy.deepcopy(families), copy.deepcopy(runbooks), copy.deepcopy(resolution)
        mutate(f2, r2, idx2)
        if not check_state(f2, r2, idx2):
            missed.append(label)
    if missed:
        print(f"FAIL: mutations missed: {missed}")
        return 1
    print(f"mutations: {len(cases)} / {len(cases)} deliberate mutations caught")
    return 0


def main() -> int:
    b = load_builder()
    expected = b.build()
    errors: list[str] = []
    stale = sorted(str(p.relative_to(PKG)) for p, txt in expected.items() if not p.exists() or p.read_text() != txt)
    if stale:
        errors.append("build: not reproducible from tools/build_families.py: " + ", ".join(stale))

    families = {p.stem: json.loads(p.read_text()) for p in sorted((PKG / "families").glob("*.json"))}
    runbooks = {p.stem: p.read_text() for p in sorted((PKG / "runbooks").glob("*.md"))}
    resolution = json.loads((PKG / "runbook-resolution.json").read_text())
    errors += check_state(families, runbooks, resolution)

    if "--self-test-mutations" in sys.argv[1:]:
        if self_test_mutations(families, runbooks, resolution) != 0:
            return 1

    c = resolution["counts"]
    print(f"families: {c['families']} families, {c['runbooks']} runbooks; "
          f"{c['workflowsCovered']} workflows, {c['machinesCovered']} machines, "
          f"{c['agentsCovered']} agents, {c['assetTypesCovered']} asset types covered")
    for e in errors:
        print("FAIL: " + e)
    print("PASS" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
