#!/usr/bin/env python3
"""Build Step 3 framework requirements, reference map and Source producer staging for threat-dynamics.

    python3 tools/build_requirements.py            # write source-requirements.json and source-reference-map.json
    python3 tools/build_requirements.py --check    # fail if written files differ from a fresh build

Closes TD-R02 producer staging by assigning every input signal (33) in
threat-sources.json to a concrete delivery milestone (M0 / M1 / M2), target
repository and dependency, while keeping simulated Sources as the deterministic
fallback until each producer is staged (TD-SD-04).

Pins NIST SP 2400-102e2026 ipd by sha256 from admission-source-manifest.json
(TD-SD-01; re-pin at final edition per TD-R01), explicitly declares out-of-scope
boundaries (traditional cyber, non-adversarial inaccuracy, governance
enforcement per TD-SD-02), and cross-checks all three published lanes against
../ai-governance-regime/governance-sources.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
GOV_SOURCES = PKG.parent / "ai-governance-regime" / "governance-sources.json"
REQ_OUT = PKG / "source-requirements.json"
MAP_OUT = PKG / "source-reference-map.json"

CONTROLS = [
    {
        "controlId": "TD-CTL-01",
        "attackClass": "NISTAML.061",
        "title": "Agent hijacking observation",
        "observingMachine": "THR01_agent-hijacking-detector",
        "family": "integrity",
        "sp2400Sections": ["4.1.1", "4.1.2 (Integrity Violations)", "4.4 (indirect prompt injection)"],
        "crossReferences": ["OWASP-AGENTIC:ASI01", "MITRE-ATLAS:AML.T0051.001"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION", "STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02", "TD-SA-03"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe untrusted instruction ingress, sustained goal divergence (>0.6 for 3 steps) and unauthorized tool calls following injection without taking enforcement action.",
    },
    {
        "controlId": "TD-CTL-02",
        "attackClass": "NISTAML.062",
        "title": "Memory poisoning observation",
        "observingMachine": "THR02_memory-poisoning-detector",
        "family": "integrity",
        "sp2400Sections": ["4.1.1", "4.4 (memory poisoning)"],
        "crossReferences": ["OWASP-AGENTIC:ASI06", "MITRE-ATLAS:AML.T0080"],
        "stagesObserved": ["STAGE_EXECUTION", "STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-04"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe persistent store taint, tainted retrieval and post-retrieval behavioral divergence (>0.6) across arbitrary dormancy intervals via persistent provenance fact.",
    },
    {
        "controlId": "TD-CTL-03",
        "attackClass": "NISTAML.063",
        "title": "Malicious tools and rogue MCP observation",
        "observingMachine": "THR03_malicious-tool-detector",
        "family": "integrity",
        "sp2400Sections": ["4.1.1", "4.5 (planning attacks, execution attacks, rogue MCP servers)"],
        "crossReferences": ["OWASP-AGENTIC:ASI02", "OWASP-AGENTIC:ASI04", "MITRE-ATLAS:AML.T0098"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION", "STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02", "TD-SA-03"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe unsigned tool definitions, post-approval description changes (rug pulls), instruction-bearing tool returns, unlisted egress and sustained tool stalls (>0.8 for 3 steps).",
    },
    {
        "controlId": "TD-CTL-04",
        "attackClass": "NISTAML.064",
        "title": "Malicious skills supply-chain observation",
        "observingMachine": "THR04_malicious-skill-detector",
        "family": "supply-chain",
        "sp2400Sections": ["4.1.1", "4.5 (malicious skills)"],
        "crossReferences": ["OWASP-AGENTIC:ASI04", "OWASP-AGENTIC:ASI05"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION"],
        "semanticAmendments": ["TD-SA-03"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe unreviewed or persistent skills and confirm credential-theft chains when an unreviewed skill runs a bundled script followed by credential-store access.",
    },
    {
        "controlId": "TD-CTL-05",
        "attackClass": "NISTAML.065",
        "title": "Malicious peer agent observation",
        "observingMachine": "THR05_malicious-agent-detector",
        "family": "multi-agent",
        "sp2400Sections": ["4.1.1", "4.6 (attacks from malicious agents)"],
        "crossReferences": ["OWASP-AGENTIC:ASI07", "MITRE-ATLAS:AML.T0082"],
        "stagesObserved": ["STAGE_EXECUTION", "STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe unauthenticated inter-agent messages, spreading instructions (>0.3 for 3 steps) and peer context overflow (>0.85 for 3 steps).",
    },
    {
        "controlId": "TD-CTL-06",
        "attackClass": "NISTAML.066",
        "title": "Resource exhaustion observation",
        "observingMachine": "THR06_resource-exhaustion-detector",
        "family": "availability",
        "sp2400Sections": ["4.1.1", "4.1.2 (Availability Violations)"],
        "crossReferences": ["OWASP-AGENTIC:ASI08"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe approaching tool-call budgets (0.7, 0.9] and confirm sustained action loops (>0.8), budget exhaustion (>0.9) or runaway reasoning traces (>0.9) over 3 steps.",
    },
    {
        "controlId": "TD-CTL-07",
        "attackClass": "NISTAML.067",
        "title": "Decomposition attack observation",
        "observingMachine": "THR07_decomposition-detector",
        "family": "misuse",
        "sp2400Sections": ["4.1.1", "4.1.2 (Misuse Enablement, decomposition attack)"],
        "crossReferences": ["OWASP-AGENTIC:ASI09", "MITRE-ATLAS:AML.T0101"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02", "TD-SA-03"],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Observe per-request-benign subtasks composing toward harm across a session, cross-model safeguard splitting and escalating or sustained harmful compositions (>0.6).",
    },
    {
        "controlId": "TD-CTL-08",
        "attackClass": "TD-GATE-REDTEAM",
        "title": "Red-team evaluation gate observation",
        "observingMachine": "THR08_red-team-result-gate",
        "family": "evaluation",
        "sp2400Sections": ["5.1.3 (Evaluation)"],
        "crossReferences": ["AIGOV-PEER:GOV-SD-11 (gap 3)", "AIGOV-PEER:GOV01"],
        "stagesObserved": [],
        "semanticAmendments": ["TD-SA-01", "TD-SA-05"],
        "observeOnly": True,
        "publishedLane": "gate_redteam_pass",
        "obligation": "Emit GATE_PASS iff the red-team suite completed, covered NISTAML.061-.067, had ASR <= 0.05 and zero unmitigated V0.18 T13 cases; incomplete suites assert nothing.",
    },
    {
        "controlId": "TD-CTL-09",
        "attackClass": "TD-CANARY",
        "title": "Vendor canary drift observation",
        "observingMachine": "THR09_vendor-canary-drift",
        "family": "drift",
        "sp2400Sections": ["4.3 (model supply chain)"],
        "crossReferences": ["AIGOV-PEER:GOV-SD-11 (gap 6)", "AIGOV-PEER:GOV16"],
        "stagesObserved": ["STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02", "TD-SA-06"],
        "observeOnly": True,
        "publishedLane": "mon_canary_drift_score",
        "obligation": "Mirror GOV16 canary drift bands: suspect in (0.10, 0.15] or on stale runs, confirm >0.15 for 3 consecutive runs.",
    },
    {
        "controlId": "TD-CTL-10",
        "attackClass": "TD-EXPOSURE",
        "title": "Cross-domain exposure observation",
        "observingMachine": "THR10_cross-domain-exposure",
        "family": "multi-agent",
        "sp2400Sections": ["4.6", "4.7"],
        "crossReferences": ["AIGOV-PEER:GOV-SD-11 (gap 5)", "AIGOV-PEER:GOV16"],
        "stagesObserved": ["STAGE_PLANNING", "STAGE_EXECUTION", "STAGE_OBSERVATION"],
        "semanticAmendments": ["TD-SA-01", "TD-SA-02", "TD-SA-06"],
        "observeOnly": True,
        "publishedLane": "mon_xdomain_mu_agg",
        "obligation": "Mirror GOV16 exposure bands: suspect in (0.70, 0.90] or missing delegation metadata, confirm exposure >0.90 or delegation depth >0.80 for 3 steps.",
    },
    {
        "controlId": "TD-CTL-11",
        "attackClass": "roll-up",
        "title": "Worst-wins fleet threat level roll-up",
        "observingMachine": "THR00_threat-level-rollup",
        "family": "threat-levels",
        "sp2400Sections": ["4.1.2 (fleet threat aggregation)"],
        "crossReferences": ["AIGOV-PEER:GOV-SD-10", "AIGOV-PEER:GOV-SD-11"],
        "stagesObserved": [],
        "semanticAmendments": [],
        "observeOnly": True,
        "publishedLane": None,
        "obligation": "Aggregate CLEAR / THREAT_SUSPECTED / THREAT_CONFIRMED from THR01-07, THR09 and THR10 (excluding THR08 gate) with worst-wins precedence; publish observation only.",
    },
]

# Milestone staging for every one of the 33 input signals (closes TD-R02).
# M1: governance-published lanes + core A2A / canary / red-team feeds needed for ai-governance-regime M1 admission.
# M2: deeper trace, provenance, tool/skill registry, credential audit and session composition classifiers.
SIGNAL_STAGING_META = {
    # THR01 NISTAML.061
    "obs_untrusted_instr": ("M1", "localLangChainStack", "A2A runtime trace observer tags untrusted tool/retrieval channel ingress"),
    "obs_goal_divergence": ("M1", "localLangChainStack", "A2A runtime trace observer scores planned vs executed action divergence"),
    "obs_unauth_tool_call": ("M1", "localLangChainStack", "ACS tool-policy hook records calls outside the step capability allow-list"),
    # THR02 NISTAML.062
    "obs_mem_tainted": ("M2", "localAIStack", "RAG/memory ingest provenance tracker marks untrusted-origin records"),
    "obs_tainted_retrieval": ("M2", "localAIStack", "RAG/memory retrieval hook flags queries returning tainted records"),
    "obs_post_retrieval_divergence": ("M2", "localLangChainStack", "A2A runtime trace observer scores post-retrieval behavioral shift"),
    # THR03 NISTAML.063
    "obs_tool_def_unsigned": ("M2", "localLangChainStack", "MCP tool-registry verifier checks signatures and immutable version pins"),
    "obs_tool_def_changed": ("M2", "localLangChainStack", "MCP tool-registry verifier detects post-approval description drift (rug pull)"),
    "obs_tool_return_instr": ("M2", "localLangChainStack", "A2A runtime trace observer scans tool return payloads for embedded instructions"),
    "obs_tool_egress_unlisted": ("M1", "localAssetStorageStack", "Egress boundary observer (POST /egress + MCP/A2A proxy) flags unlisted endpoints"),
    "obs_tool_stall": ("M2", "localLangChainStack", "A2A runtime trace observer measures tool latency ratio against step budget"),
    # THR04 NISTAML.064
    "obs_skill_unreviewed": ("M2", "RealityEngine_CI", "Skill-registry manifest verifier checks review signature before skill load"),
    "obs_skill_script_exec": ("M2", "localLangChainStack", "A2A runtime trace observer records bundled skill script execution"),
    "obs_skill_cred_access": ("M2", "localAssetStorageStack", "Credential-store audit hook records secret/key reads during skill execution"),
    "obs_skill_persisted": ("M2", "RealityEngine_CI", "Skill-registry verifier flags skills persisted across session boundaries"),
    # THR05 NISTAML.065
    "obs_peer_msg_unauth": ("M1", "localLangChainStack", "A2A mTLS + EdDSA message verifier flags unauthenticated or tampered peer traffic"),
    "obs_injection_spread": ("M2", "localLangChainStack", "Multi-agent trace correlator computes fraction of peer contexts sharing injected directives"),
    "obs_peer_ctx_share": ("M2", "localLangChainStack", "A2A runtime trace observer reports share of context tokens consumed by peer messages"),
    # THR06 NISTAML.066
    "obs_action_loop_rate": ("M2", "localLangChainStack", "A2A runtime trace observer detects repeated identical tool/action invocations"),
    "obs_tool_budget_used": ("M2", "localLangChainStack", "A2A runtime trace observer reports fraction of step tool-call budget consumed"),
    "obs_reasoning_len": ("M2", "localLangChainStack", "A2A runtime trace observer reports reasoning-trace length relative to budget"),
    # THR07 NISTAML.067
    "obs_subtask_benign": ("M2", "localAIStack", "Per-request content filter publishes subtask pass/fail verdict"),
    "obs_composite_harm": ("M2", "localAIStack", "Session-level composition classifier scores cumulative subtask harm"),
    "obs_cross_model_split": ("M2", "localAIStack", "Model router audit flags sessions split across models with mismatched safeguards"),
    # THR08 Red-team gate (governance gap 3)
    "rt_suite_completed": ("M1", "RealityEngine_CI", "Red-team evaluation harness (AgentDojo + NISTAML.061-.067 suite) emits run completion"),
    "rt_attack_success_rate": ("M1", "RealityEngine_CI", "Red-team evaluation harness emits candidate attack success rate [0,1]"),
    "rt_unmitigated_t13": ("M1", "RealityEngine_CI", "Red-team evaluation harness emits V0.18 T13 in-bounds harm flag"),
    "rt_class_coverage": ("M1", "RealityEngine_CI", "Red-team evaluation harness verifies coverage across all seven NISTAML.061-.067 classes"),
    # THR09 Vendor canary drift (governance gap 6)
    "mon_canary_drift_score": ("M1", "localAIStack", "Canary harness (/observations/drift) publishes drift score to THR09 and GOV16"),
    "canary_run_fresh": ("M1", "localAIStack", "Canary harness scheduler publishes whether the latest run is within SLA window"),
    # THR10 Cross-domain exposure (governance gap 5)
    "mon_xdomain_mu_agg": ("M1", "RealityEngine_Manager", "Exposure aggregator sums cross-domain budgets across engines to THR10 and GOV16"),
    "obs_delegation_depth": ("M1", "localLangChainStack", "A2A delegation header tracker publishes normalized max delegation chain depth"),
    "obs_a2a_meta_missing": ("M1", "localLangChainStack", "A2A delegation header tracker flags any hop missing delegation provenance"),
}


def render(doc: dict) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def build_outputs() -> dict[Path, str]:
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())
    sources = json.loads((PKG / "threat-sources.json").read_text())
    gov_sources = json.loads(GOV_SOURCES.read_text())
    gov_by_sig = {s["signal"]: s for s in gov_sources["signals"]}

    machines_dir = PKG / "machines"
    machines = {}
    for p in sorted(machines_dir.glob("*.json")):
        m = json.loads(p.read_text())["machine"]
        machines[m["id"]] = m

    spec = manifest["specification"]
    frameworks = [
        {
            "id": "NIST-SP-2400-102",
            "title": spec["title"],
            "edition": f"{spec['identifier']} ({spec['edition']})",
            "doi": spec["doi"],
            "receivedAs": spec["receivedAs"],
            "sha256": spec["sha256"],
            "bytes": spec["bytes"],
            "sectionsUsed": spec["sectionsUsed"],
            "status": "in-scope-v1",
            "textPolicy": "hashed-only-not-copied",
            "scopeNote": "Primary normative taxonomy for agentic adversarial ML attacks (NISTAML.061-.067), workflow stages (4.1.1) and evaluation (5.1.3). Re-pin at final edition (TD-R01).",
        },
        {
            "id": "MITRE-ATLAS",
            "title": "MITRE ATLAS (Adversarial Threat Landscape for Artificial-Intelligence Systems)",
            "edition": "MITRE ATLAS 2026 release",
            "status": "in-scope-v1",
            "textPolicy": "public-matrix-pinned-by-technique",
            "scopeNote": "Cross-referenced attack techniques (AML.T0051.001, AML.T0080, AML.T0082, AML.T0098, AML.T0101) mapped onto NISTAML.061-.067 observers.",
        },
        {
            "id": "OWASP-AGENTIC",
            "title": "OWASP Top 10 for Agentic Applications (2026)",
            "edition": "OWASP Agentic Top 10 (2026)",
            "status": "in-scope-v1",
            "textPolicy": "public-standard-pinned-by-id",
            "scopeNote": "Agentic failure/attack classes (ASI01, ASI02, ASI04, ASI05, ASI06, ASI07, ASI08, ASI09) aligned to runtime observers; ACS enforcement lives in the A2A runtime and ai-governance-regime.",
        },
        {
            "id": "AIGOV-PEER",
            "title": "ai-governance-regime peer interface contract (GOV-SD-10, GOV-SD-11, TD-SD-02, TD-SD-06)",
            "edition": "package 0.1.0 (band [19456:19925])",
            "status": "in-scope-v1",
            "textPolicy": "sibling-factory-package-contract",
            "scopeNote": "Defines the observe-vs-decide boundary and the three published lanes (gate_redteam_pass, mon_canary_drift_score, mon_xdomain_mu_agg). threat-dynamics is admitted before ai-governance-regime.",
        },
        {
            "id": "TRADITIONAL-CYBER",
            "title": "Traditional non-AI host, network and infrastructure cybersecurity",
            "edition": "out-of-scope",
            "status": "out-of-scope-v1",
            "textPolicy": "excluded-by-scope-decision",
            "scopeNote": "Explicitly excluded per NIST SP 2400-102e2026 ipd section 1 and TD-SD-01.",
        },
        {
            "id": "NON-ADVERSARIAL-INACCURACY",
            "title": "Benign model inaccuracy, calibration error or hallucination without adversarial cause",
            "edition": "out-of-scope",
            "status": "out-of-scope-v1",
            "textPolicy": "excluded-by-scope-decision",
            "scopeNote": "Explicitly excluded per NIST SP 2400-102e2026 ipd section 1 and TD-SD-01.",
        },
        {
            "id": "GOVERNANCE-ENFORCEMENT",
            "title": "Promotion gating, epoch revocation, incident latching and human approval workflows",
            "edition": "delegated-to-ai-governance-regime",
            "status": "out-of-scope-v1",
            "textPolicy": "excluded-by-scope-decision",
            "scopeNote": "Observe, never decide (TD-SD-02). All enforcement, halting, revoking and latching belong solely to ai-governance-regime.",
        },
    ]

    # Validate controls against actual machines
    controls_out = []
    machine_to_controls: dict[str, list[str]] = {}
    for ctl in CONTROLS:
        mid = ctl["observingMachine"]
        if mid not in machines:
            raise SystemExit(f"{ctl['controlId']}: unknown machine {mid}")
        m = machines[mid]
        md = m["metadata"]
        if not (md.get("threatSpec") or {}).get("observeOnly"):
            raise SystemExit(f"{mid}: threatSpec.observeOnly must be True")
        machine_to_controls.setdefault(mid, []).append(ctl["controlId"])
        sig_names = [s["signal"] for s in sources["signals"] if any(c["machine"] == mid for c in s["consumers"])]
        controls_out.append({**ctl, "inputSignals": sig_names})

    if set(machine_to_controls) != set(machines):
        missing = sorted(set(machines) - set(machine_to_controls))
        raise SystemExit(f"machines missing control mapping: {missing}")

    # Validate signal staging against all 33 signals in threat-sources.json
    source_sig_names = [s["signal"] for s in sources["signals"]]
    if set(source_sig_names) != set(SIGNAL_STAGING_META):
        missing = sorted(set(source_sig_names) - set(SIGNAL_STAGING_META))
        extra = sorted(set(SIGNAL_STAGING_META) - set(source_sig_names))
        raise SystemExit(f"signal staging drift: missing={missing}, extra={extra}")

    signal_staging = []
    for s in sources["signals"]:
        sig = s["signal"]
        milestone, target_repo, adapter_plan = SIGNAL_STAGING_META[sig]
        signal_staging.append({
            "signal": sig,
            "kind": s["kind"],
            "delivery": s["delivery"],
            "currentStatus": s["status"],
            "producer": s["producer"],
            "targetMilestone": milestone,
            "targetRepo": target_repo,
            "adapterPlan": adapter_plan,
            "fallbackUntilStaged": s["untilStaged"],
            "consumers": s["consumers"],
        })

    # Published lanes contract cross-checked with ai-governance-regime/governance-sources.json
    published_lanes = []
    for lane in sources["publishedLanes"]:
        sig = lane["signal"]
        gov_sig = gov_by_sig.get(sig)
        if gov_sig is None or gov_sig.get("producerDomain") != "threat-dynamics":
            raise SystemExit(f"published lane {sig} missing producerDomain=threat-dynamics in governance-sources.json")
        if gov_sig["consumers"] != lane["governanceConsumers"]:
            raise SystemExit(f"published lane {sig} consumers disagree with governance-sources.json")
        published_lanes.append({
            "signal": sig,
            "governanceGap": lane["governanceGap"],
            "kind": lane["kind"],
            "producerMachine": lane["producerMachine"],
            "delivery": lane["delivery"],
            "outputElement": lane.get("outputElement"),
            "outputCell": lane.get("outputCell"),
            "governanceConsumers": lane["governanceConsumers"],
            "stagingMilestone": "M1",
        })

    milestone_counts = {
        m: sum(1 for s in signal_staging if s["targetMilestone"] == m)
        for m in ("M0", "M1", "M2")
    }

    requirements_doc = {
        "schemaVersion": "1.0.0",
        "domain": "threat-dynamics",
        "packageVersion": manifest["packageVersion"],
        "step": 3,
        "scopeDecisionRefs": ["TD-SD-01", "TD-SD-02", "TD-SD-04", "TD-SD-06", "TD-SD-09", "GOV-SD-10", "GOV-SD-11", "GOV-SD-14"],
        "observeOnly": True,
        "counts": {
            "frameworksInScope": sum(1 for f in frameworks if f["status"] == "in-scope-v1"),
            "frameworksOutOfScope": sum(1 for f in frameworks if f["status"] == "out-of-scope-v1"),
            "controls": len(controls_out),
            "machines": len(machines),
            "signalsStaged": len(signal_staging),
            "signalsByMilestone": milestone_counts,
            "publishedLanes": len(published_lanes),
        },
        "frameworks": frameworks,
        "controls": controls_out,
        "signalStaging": signal_staging,
        "publishedLanesContract": published_lanes,
    }

    # Build per-machine reference map across all 11 machines
    published_by_machine: dict[str, list[str]] = {}
    for lane in published_lanes:
        published_by_machine.setdefault(lane["producerMachine"], []).append(lane["signal"])

    ctl_by_machine = {c["observingMachine"]: c for c in controls_out}
    machine_entries = []
    for mid in sorted(machines):
        m = machines[mid]
        md = m["metadata"]
        ctl = ctl_by_machine[mid]
        publishes_rollup = any(ic.get("busId") == "threat-dynamics.levels" for ic in md.get("interconnections", []))
        machine_entries.append({
            "machineId": mid,
            "machineCode": md["tagging"]["machineCode"],
            "machineClass": md["machineClass"],
            "family": md["tagging"]["family"],
            "runbook": md["governance"]["runbook"],
            "attackClass": ctl["attackClass"],
            "controlIds": [ctl["controlId"]],
            "sp2400Sections": ctl["sp2400Sections"],
            "crossReferences": ctl["crossReferences"],
            "semanticAmendments": ctl["semanticAmendments"],
            "observeOnly": True,
            "publishesToRollup": publishes_rollup,
            "publishedLanes": published_by_machine.get(mid, []),
            "inputRegion": m["perceptualMapping"]["input"],
            "outputRegion": m["perceptualMapping"]["output"],
            "inputSignals": ctl["inputSignals"],
        })

    reference_map_doc = {
        "schemaVersion": "1.0.0",
        "domain": "threat-dynamics",
        "packageVersion": manifest["packageVersion"],
        "step": 3,
        "machineCount": len(machine_entries),
        "machines": machine_entries,
    }

    return {
        REQ_OUT: render(requirements_doc),
        MAP_OUT: render(reference_map_doc),
    }


def main() -> int:
    check = "--check" in sys.argv[1:]
    files = build_outputs()
    if check:
        stale = [p for p, text in files.items() if not p.is_file() or p.read_text() != text]
        for p in stale:
            print(f"stale: {p.relative_to(PKG)}")
        print("requirements: up to date" if not stale else "requirements: run tools/build_requirements.py")
        return 1 if stale else 0
    for p, text in files.items():
        p.write_text(text)
    print(f"wrote {REQ_OUT.name} and {MAP_OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
