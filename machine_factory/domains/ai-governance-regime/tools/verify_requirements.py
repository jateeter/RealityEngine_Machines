#!/usr/bin/env python3
"""Verify Step 3 framework requirements, crosswalk and producer staging, offline.

    python3 tools/verify_requirements.py
    python3 tools/verify_requirements.py --self-test-mutations

Checks source-requirements.json and source-reference-map.json:
  * build      - byte-identical to tools/build_requirements.py output;
  * frameworks - every framework explicitly marked in-scope-v1 or out-of-scope-v1;
                 no control cites an out-of-scope framework (GOV-SD-14);
  * baseline   - pinned baseline sha256 matches intake/BASELINE-V0.19-NIST.md;
  * crosswalk  - GOV-R28 corrections enforced (separation of duties under A.3.2-A.3.3,
                 runtime monitoring under A.9.2-A.9.4, event logging under A.6.2.8);
  * coverage   - every machine (18) appears in source-reference-map.json with valid
                 controls, workflows and catalogued asset types;
  * staging    - every input signal (37) and completion Source (16) in
                 governance-sources.json has an owner repo, target milestone and
                 matching consumer list (GOV-SD-16, GOV-R20).
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
VALID_FW_STATUS = {"in-scope-v1", "out-of-scope-v1"}
VALID_MILESTONES = {"M0-existing", "M1-admission-v1", "M2-hardening-post-admission"}


def load_builder():
    spec = importlib.util.spec_from_file_location("build_requirements", PKG / "tools" / "build_requirements.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_docs(req: dict, refmap: dict) -> list[str]:
    errors: list[str] = []
    fail = errors.append

    sources = json.loads((PKG / "governance-sources.json").read_text())
    catalog = json.loads((PKG / "document-asset-catalog.json").read_text())
    workflows = json.loads((PKG / "agentic-workflow-contract.json").read_text())
    machines = sorted(p.stem for p in (PKG / "machines").glob("*.json"))
    asset_ids = {t["assetTypeId"] for t in catalog["assetTypes"]}
    wf_ids = {w["id"] for w in workflows["workflows"]}

    # frameworks
    fws = req.get("frameworks", [])
    fw_by_id = {}
    for f in fws:
        if f.get("status") not in VALID_FW_STATUS:
            fail(f"frameworks: {f.get('id')} has invalid status {f.get('status')}")
        if f["id"] in fw_by_id:
            fail(f"frameworks: duplicate id {f['id']}")
        fw_by_id[f["id"]] = f
    in_scope = {fid for fid, f in fw_by_id.items() if f["status"] == "in-scope-v1"}
    if not in_scope:
        fail("frameworks: no in-scope-v1 frameworks declared")

    # baseline hash
    bl = req.get("baseline", {})
    bl_path = PKG / bl.get("path", "")
    if not bl_path.is_file():
        fail(f"baseline: missing {bl.get('path')}")
    elif hashlib.sha256(bl_path.read_bytes()).hexdigest() != bl.get("sha256"):
        fail("baseline: sha256 mismatch against intake file")

    # controls & GOV-R28 crosswalk assertions
    ctl_ids = set()
    iso_refs_by_id = {}
    for c in req.get("controls", []):
        cid = c["id"]
        if cid in ctl_ids:
            fail(f"controls: duplicate id {cid}")
        ctl_ids.add(cid)
        if c["frameworkId"] not in in_scope:
            fail(f"controls: {cid} cites out-of-scope or unknown framework {c['frameworkId']} (GOV-SD-14)")
        bad_ev = set(c["requiredEvidence"]) - asset_ids
        if bad_ev:
            fail(f"controls: {cid} names unknown evidence asset(s): {sorted(bad_ev)}")
        bad_m = set(c["enforcingMachines"]) - set(machines)
        if bad_m:
            fail(f"controls: {cid} names unknown machine(s): {sorted(bad_m)}")
        bad_w = set(c["workflows"]) - wf_ids
        if bad_w:
            fail(f"controls: {cid} names unknown workflow(s): {sorted(bad_w)}")
        if c["frameworkId"] == "ISO-IEC-42001":
            iso_refs_by_id[cid] = c["reference"]

    # GOV-R28 specific filing checks
    sod = [c for c in req.get("controls", []) if c["frameworkId"] == "ISO-IEC-42001" and "separation of duties" in c["obligation"].lower() or (c["id"] == "GOV-CTL-02")]
    if not any("A.3.2" in c["reference"] for c in sod):
        fail("crosswalk: separation of duties must be filed under ISO/IEC 42001 A.3.2 (GOV-R28)")
    rtmon = [c for c in req.get("controls", []) if c["frameworkId"] == "ISO-IEC-42001" and "GOV07_exposure-budget-watchdog" in c["enforcingMachines"]]
    if not any("A.9.2" in c["reference"] for c in rtmon):
        fail("crosswalk: runtime oversight watchdogs must be filed under ISO/IEC 42001 A.9.2-A.9.4 (GOV-R28)")
    evlog = [c for c in req.get("controls", []) if c["frameworkId"] == "ISO-IEC-42001" and "A.6.2.8" in c["reference"]]
    if not evlog:
        fail("crosswalk: automated event logging must be filed under ISO/IEC 42001 A.6.2.8 (GOV-R28)")

    # producer staging
    staging = req.get("producerStaging", {})
    want_sigs = {s["signal"]: [x["machine"] for x in s["consumers"]] for s in sources["signals"]}
    got_sigs = {r["signal"]: r for r in staging.get("inputSignals", [])}
    missing_sigs = sorted(set(want_sigs) - set(got_sigs))
    extra_sigs = sorted(set(got_sigs) - set(want_sigs))
    if missing_sigs:
        fail(f"staging: missing input signals: {missing_sigs}")
    if extra_sigs:
        fail(f"staging: unknown input signals: {extra_sigs}")
    for sig, row in got_sigs.items():
        if row.get("targetMilestone") not in VALID_MILESTONES:
            fail(f"staging: {sig} has invalid milestone {row.get('targetMilestone')}")
        if not row.get("ownerRepo"):
            fail(f"staging: {sig} missing ownerRepo")
        if sig in want_sigs and row.get("consumers") != want_sigs[sig]:
            fail(f"staging: {sig} consumers {row.get('consumers')} != governance-sources.json {want_sigs[sig]}")

    want_comp = {c["sensorId"] for c in sources["completionSources"]}
    got_comp = {r["sensorId"] for r in staging.get("completionSources", [])}
    if want_comp != got_comp:
        fail(f"staging: completion Sources mismatch (missing={sorted(want_comp - got_comp)}, extra={sorted(got_comp - want_comp)})")

    # source-reference-map coverage
    mapped = {m["machineId"]: m for m in refmap.get("machines", [])}
    if set(mapped) != set(machines):
        fail(f"refmap: machine set mismatch (missing={sorted(set(machines) - set(mapped))}, extra={sorted(set(mapped) - set(machines))})")
    for mid, entry in mapped.items():
        if not entry.get("controlIds"):
            fail(f"refmap: {mid} has no controlIds")
        bad_c = set(entry.get("controlIds", [])) - ctl_ids
        if bad_c:
            fail(f"refmap: {mid} cites unknown controlIds {sorted(bad_c)}")
        bad_e = set(entry.get("evidenceAssetTypeIds", [])) - asset_ids
        if bad_e:
            fail(f"refmap: {mid} cites unknown evidence {sorted(bad_e)}")

    return errors


def self_test_mutations(req: dict, refmap: dict) -> int:
    cases = [
        ("out-of-scope framework cited", lambda r, m: r["controls"][0].update(frameworkId="CO-AI-ACT")),
        ("signal dropped from staging", lambda r, m: r["producerStaging"]["inputSignals"].pop()),
        ("A.3.2 separation of duties misfiled under A.6", lambda r, m: [c.update(reference="A.6.2.1") for c in r["controls"] if c["id"] == "GOV-CTL-02"]),
        ("machine dropped from refmap", lambda r, m: m["machines"].pop()),
        ("unknown evidence asset cited", lambda r, m: r["controls"][0]["requiredEvidence"].append("NONEXISTENT-ASSET")),
    ]
    missed = []
    for label, mutate in cases:
        r2, m2 = copy.deepcopy(req), copy.deepcopy(refmap)
        mutate(r2, m2)
        if not check_docs(r2, m2):
            missed.append(label)
    if missed:
        print(f"FAIL: mutations missed: {missed}")
        return 1
    print(f"mutations: {len(cases)} / {len(cases)} deliberate mutations caught")
    return 0


def main() -> int:
    b = load_builder()
    built_req, built_map = b.build()
    req_text = (PKG / "source-requirements.json").read_text()
    map_text = (PKG / "source-reference-map.json").read_text()
    errors: list[str] = []
    if req_text != b.render(built_req) or map_text != b.render(built_map):
        errors.append("build: source-requirements.json or source-reference-map.json differs from tools/build_requirements.py")
    req, refmap = json.loads(req_text), json.loads(map_text)
    errors += check_docs(req, refmap)

    if "--self-test-mutations" in sys.argv[1:]:
        if self_test_mutations(req, refmap) != 0:
            return 1

    print(f"requirements: {req['counts']['frameworksInScopeV1']} in-scope / {req['counts']['frameworksOutOfScopeV1']} out-of-scope frameworks; "
          f"{req['counts']['controls']} controls; {req['counts']['stagedInputSignals']} signals + {req['counts']['stagedCompletionSources']} completions; "
          f"{refmap['machineCount']} machines mapped")
    for e in errors:
        print("FAIL: " + e)
    print("PASS" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
