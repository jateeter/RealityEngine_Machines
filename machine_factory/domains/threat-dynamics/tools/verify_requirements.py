#!/usr/bin/env python3
"""Verify Step 3 source-requirements.json and source-reference-map.json for threat-dynamics.

    python3 tools/verify_requirements.py
    python3 tools/verify_requirements.py --self-test-mutations
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
GOV_SOURCES = PKG.parent / "ai-governance-regime" / "governance-sources.json"
REQ_PATH = PKG / "source-requirements.json"
MAP_PATH = PKG / "source-reference-map.json"
VALID_MILESTONES = {"M0", "M1", "M2"}


def validate(req: dict, rmap: dict, manifest: dict, sources: dict, gov_sources: dict, machines: dict[str, dict]) -> list[str]:
    errors: list[str] = []

    if req.get("domain") != "threat-dynamics" or rmap.get("domain") != "threat-dynamics":
        errors.append("domain must be threat-dynamics")
    if req.get("observeOnly") is not True:
        errors.append("source-requirements.json must declare observeOnly=true (TD-SD-02)")

    # Pinned SP 2400-102 sha256 matches admission-source-manifest.json
    fws = {f["id"]: f for f in req.get("frameworks", [])}
    nist = fws.get("NIST-SP-2400-102")
    if not nist:
        errors.append("NIST-SP-2400-102 framework entry missing")
    elif nist.get("sha256") != manifest["specification"]["sha256"]:
        errors.append("NIST-SP-2400-102 sha256 disagrees with admission-source-manifest.json")

    for oos in ("TRADITIONAL-CYBER", "NON-ADVERSARIAL-INACCURACY", "GOVERNANCE-ENFORCEMENT"):
        if oos not in fws or fws[oos].get("status") != "out-of-scope-v1":
            errors.append(f"out-of-scope boundary {oos} must be declared out-of-scope-v1")

    # Controls cover every machine and stay observe-only
    ctls = req.get("controls", [])
    ctl_ids = [c["controlId"] for c in ctls]
    if len(ctl_ids) != len(set(ctl_ids)):
        errors.append("duplicate controlId in source-requirements.json")
    covered_machines = {c["observingMachine"] for c in ctls}
    if covered_machines != set(machines):
        errors.append(f"controls machine coverage mismatch: missing={sorted(set(machines) - covered_machines)}, extra={sorted(covered_machines - set(machines))}")
    for c in ctls:
        if c.get("observeOnly") is not True:
            errors.append(f"{c['controlId']}: observeOnly must be true (TD-SD-02)")

    # All 33 signals staged with valid milestones and consumers
    staged = req.get("signalStaging", [])
    staged_names = [s["signal"] for s in staged]
    source_names = [s["signal"] for s in sources["signals"]]
    if len(staged_names) != len(set(staged_names)):
        errors.append("duplicate signal in signalStaging")
    if set(staged_names) != set(source_names):
        errors.append(f"signalStaging coverage mismatch: missing={sorted(set(source_names) - set(staged_names))}, extra={sorted(set(staged_names) - set(source_names))}")
    for s in staged:
        if s.get("targetMilestone") not in VALID_MILESTONES:
            errors.append(f"{s['signal']}: invalid targetMilestone {s.get('targetMilestone')}")
        if not s.get("targetRepo") or not s.get("adapterPlan"):
            errors.append(f"{s['signal']}: missing targetRepo or adapterPlan")
        if "simulated Source" not in (s.get("fallbackUntilStaged") or ""):
            errors.append(f"{s['signal']}: fallbackUntilStaged must reference simulated Source (TD-SD-04)")

    # Published lanes agree with both threat-sources.json and governance-sources.json
    gov_by_sig = {s["signal"]: s for s in gov_sources["signals"]}
    src_lanes = {l["signal"]: l for l in sources["publishedLanes"]}
    req_lanes = {l["signal"]: l for l in req.get("publishedLanesContract", [])}
    if set(req_lanes) != set(src_lanes):
        errors.append(f"publishedLanesContract mismatch: {sorted(req_lanes)} vs {sorted(src_lanes)}")
    for sig, lane in req_lanes.items():
        gs = gov_by_sig.get(sig)
        if not gs or gs.get("producerDomain") != "threat-dynamics":
            errors.append(f"published lane {sig}: missing producerDomain=threat-dynamics in governance-sources.json")
        elif gs["consumers"] != lane.get("governanceConsumers"):
            errors.append(f"published lane {sig}: governanceConsumers drifted from governance-sources.json")

    # Reference map covers all 11 machines with matching regions and runbooks
    rmap_machines = {m["machineId"]: m for m in rmap.get("machines", [])}
    if set(rmap_machines) != set(machines):
        errors.append(f"source-reference-map machine coverage mismatch: {sorted(set(machines) ^ set(rmap_machines))}")
    for mid, entry in rmap_machines.items():
        if mid not in machines:
            continue
        m = machines[mid]
        if entry.get("observeOnly") is not True:
            errors.append(f"{mid}: reference map entry must be observeOnly=true")
        if entry.get("inputRegion") != m["perceptualMapping"]["input"] or entry.get("outputRegion") != m["perceptualMapping"]["output"]:
            errors.append(f"{mid}: regions in source-reference-map.json drifted from machine file")
        if entry.get("runbook") != m["metadata"]["governance"]["runbook"]:
            errors.append(f"{mid}: runbook URN drifted from machine file")

    return errors


def self_test_mutations(req: dict, rmap: dict, manifest: dict, sources: dict, gov_sources: dict, machines: dict[str, dict]) -> list[str]:
    cases = []

    m1 = copy.deepcopy(req)
    m1["frameworks"][0]["sha256"] = "0" * 64
    cases.append(("corrupted-sp2400-sha256", m1, rmap))

    m2 = copy.deepcopy(req)
    m2["signalStaging"].pop()
    cases.append(("dropped-signal-staging", m2, rmap))

    m3 = copy.deepcopy(req)
    m3["controls"][0]["observeOnly"] = False
    cases.append(("observe-only-violated", m3, rmap))

    m4 = copy.deepcopy(req)
    m4["publishedLanesContract"][0]["governanceConsumers"][0]["cell"] = 99999
    cases.append(("drifted-published-lane-cell", m4, rmap))

    m5 = copy.deepcopy(rmap)
    m5["machines"].pop()
    cases.append(("missing-machine-in-reference-map", req, m5))

    missed: list[str] = []
    for name, bad_req, bad_rmap in cases:
        errs = validate(bad_req, bad_rmap, manifest, sources, gov_sources, machines)
        if not errs:
            missed.append(f"mutation {name} was NOT caught")
        else:
            print(f"mutation caught [{name}]: {errs[0]}")
    return missed


def main() -> int:
    run_mutations = "--self-test-mutations" in sys.argv[1:]
    failures: list[str] = []

    b = subprocess.run([sys.executable, str(PKG / "tools" / "build_requirements.py"), "--check"], capture_output=True, text=True)
    if b.stdout.strip():
        print(b.stdout.strip().splitlines()[-1])
    if b.returncode:
        failures.append("source-requirements.json or source-reference-map.json is not the builder's output")

    req = json.loads(REQ_PATH.read_text())
    rmap = json.loads(MAP_PATH.read_text())
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())
    sources = json.loads((PKG / "threat-sources.json").read_text())
    gov_sources = json.loads(GOV_SOURCES.read_text())
    machines = {json.loads(p.read_text())["machine"]["id"]: json.loads(p.read_text())["machine"]
                for p in sorted((PKG / "machines").glob("*.json"))}

    failures += validate(req, rmap, manifest, sources, gov_sources, machines)
    if run_mutations:
        failures += self_test_mutations(req, rmap, manifest, sources, gov_sources, machines)

    c = req["counts"]
    print(f"requirements: {c['frameworksInScope']} in-scope / {c['frameworksOutOfScope']} out-of-scope frameworks; "
          f"{c['controls']} controls; {c['signalsStaged']} signals staged ({c['signalsByMilestone']}); "
          f"{c['publishedLanes']} published lanes; {rmap['machineCount']} machines mapped")
    for line in failures:
        print(f"FAIL: {line}")
    print("PASS" if not failures else f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
