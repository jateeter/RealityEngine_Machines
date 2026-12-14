#!/usr/bin/env python3
"""Build Step 6 accountable observer families, runbooks and runbook-resolution.json for threat-dynamics.

    python3 tools/build_families.py            # write families/, runbooks/ and runbook-resolution.json
    python3 tools/build_families.py --check    # fail if written files differ from a fresh build

Produces one accountable observer family and operational runbook per threat
family declared in machines/*.json (8 families covering all 11 machines
THR00..THR10), strictly preserving TD-SD-02 (observe-only: no decision outputs,
no agents, no latches) and distinct owner vs escalation reviewer roles.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
FAM_DIR = PKG / "families"
RUN_DIR = PKG / "runbooks"
RES_OUT = PKG / "runbook-resolution.json"

FAMILY_SPECS = [
    {
        "familyId": "td_integrity",
        "machineFamily": "integrity",
        "title": "Agent Integrity Threat Observation (NISTAML.061-.063)",
        "ownerName": "THREAT::Integrity Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:integrity:v1",
        "mission": (
            "Observe agent hijacking (THR01 / NISTAML.061), memory poisoning (THR02 / NISTAML.062) and "
            "malicious tool / rogue MCP behavior (THR03 / NISTAML.063) across planning, execution and observation stages."
        ),
        "machineIds": [
            "THR01_agent-hijacking-detector",
            "THR02_memory-poisoning-detector",
            "THR03_malicious-tool-detector",
        ],
        "operationalSteps": [
            "Confirm simulated or staged A2A trace, memory provenance and MCP tool-registry Sources are feeding cells [19936:19972].",
            "On THREAT_SUSPECTED (AMBER), record the SP 2400-102 4.1.1 stage bit (STAGE_PLANNING / STAGE_EXECUTION / STAGE_OBSERVATION) and correlate with active A2A episode traces.",
            "On THREAT_CONFIRMED (RED), publish to threat-dynamics.levels (THR00) and notify ai-governance-regime incident responders (W4); never halt, revoke or latch inside threat-dynamics (TD-SD-02).",
            "Remember output persistence (TD-SD-08): latched outputs reflect the last asserted observation until a subsequent CES matches.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). No agent is dispatched by threat-dynamics. Containment, revocation and incident latching "
            "are executed solely by ai-governance-regime W3/W4 after reviewing published observations."
        ),
    },
    {
        "familyId": "td_supply_chain",
        "machineFamily": "supply-chain",
        "title": "Skill Supply-Chain Threat Observation (NISTAML.064)",
        "ownerName": "THREAT::Supply-Chain Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:supply-chain:v1",
        "mission": (
            "Observe unreviewed, persistent and credential-accessing agent skills (THR04 / NISTAML.064) "
            "without mutating skill registries or revoking credentials inside this domain."
        ),
        "machineIds": [
            "THR04_malicious-skill-detector",
        ],
        "operationalSteps": [
            "Confirm skill-registry verifier, trace observer and credential-store audit Sources feed cells [19984:19987].",
            "On THREAT_SUSPECTED (unreviewed skill or isolated credential read), log the active skill provenance digest and stage.",
            "On THREAT_CONFIRMED (unreviewed skill script execution followed by credential access, TD-SA-03), publish to THR00 and escalate to ai-governance-regime W4.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). Skill quarantine and credential rotation are performed outside threat-dynamics by "
            "ai-governance-regime and infrastructure operators."
        ),
    },
    {
        "familyId": "td_multi_agent",
        "machineFamily": "multi-agent",
        "title": "Multi-Agent Threat & Cross-Domain Exposure Observation (NISTAML.065, Gap 5)",
        "ownerName": "THREAT::Multi-Agent Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:multi-agent:v1",
        "mission": (
            "Observe malicious peer-agent propagation (THR05 / NISTAML.065) and cross-domain exposure / delegation depth "
            "(THR10 / governance gap 5), mirroring GOV16 exposure bands (TD-SA-06)."
        ),
        "machineIds": [
            "THR05_malicious-agent-detector",
            "THR10_cross-domain-exposure",
        ],
        "operationalSteps": [
            "Confirm A2A message integrity, trace correlator and exposure aggregator Sources feed THR05 [20000:20002] and THR10 [20080:20082].",
            "Verify mon_xdomain_mu_agg simultaneously feeds THR10 cell 20080 and GOV16 cell 19696 so observer and decider never diverge (TD-SA-06).",
            "On THREAT_SUSPECTED (tampered message, rising spread, exposure in (0.70, 0.90] or missing A2A delegation metadata), inspect peer graph depth.",
            "On THREAT_CONFIRMED (sustained 3-step spread >0.3, peer context >0.85, exposure >0.90 or delegation depth >0.80), publish to THR00; GOV16 independently enforces cross-domain cap revocation.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). Cross-domain delegation cap revocation is owned by ai-governance-regime GOV16."
        ),
    },
    {
        "familyId": "td_availability",
        "machineFamily": "availability",
        "title": "Resource Exhaustion Observation (NISTAML.066)",
        "ownerName": "THREAT::Availability Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:availability:v1",
        "mission": (
            "Observe sustained action loops, tool-call budget exhaustion and runaway reasoning traces (THR06 / NISTAML.066) "
            "using 3-step debounce (TD-SA-02) to reject benign bursts."
        ),
        "machineIds": [
            "THR06_resource-exhaustion-detector",
        ],
        "operationalSteps": [
            "Confirm A2A runtime trace observer Sources feed cells [20016:20018].",
            "On THREAT_SUSPECTED (tool budget in (0.70, 0.90]), monitor step progression; transient 2-step spikes must not confirm (TD-SA-02).",
            "On THREAT_CONFIRMED (action loop >0.8, budget >0.9 or reasoning length >0.9 for 3 consecutive steps), publish to THR00 and escalate to ai-governance-regime W3/W4.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). Hard step caps and run termination belong to the A2A runtime and ai-governance-regime."
        ),
    },
    {
        "familyId": "td_misuse",
        "machineFamily": "misuse",
        "title": "Decomposition Attack Observation (NISTAML.067)",
        "ownerName": "THREAT::Misuse Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:misuse:v1",
        "mission": (
            "Observe session-level decomposition attacks where per-request-benign subtasks compose toward harm or split "
            "across models with mismatched safeguards (THR07 / NISTAML.067)."
        ),
        "machineIds": [
            "THR07_decomposition-detector",
        ],
        "operationalSteps": [
            "Confirm per-request filter, session composition classifier and model-router audit Sources feed cells [20032:20034].",
            "On THREAT_SUSPECTED (cross-model split or composite harm in (0.30, 0.60]), log the session composition trajectory.",
            "On THREAT_CONFIRMED (escalating composition into >0.60 per TD-SA-03, or sustained >0.60 for 3 steps per TD-SA-02), publish to THR00 and notify ai-governance-regime W4.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). Session blocking and policy updates are enforced by ai-governance-regime."
        ),
    },
    {
        "familyId": "td_evaluation",
        "machineFamily": "evaluation",
        "title": "Red-Team Evaluation Gate Observation (SP 2400-102 5.1.3, Gap 3)",
        "ownerName": "THREAT::Red-Team Evaluation Observer",
        "reviewerName": "AIGOV::Domain Admission & Promotion Reviewer",
        "runbookRef": "urn:re:threat:runbook:evaluation:v1",
        "mission": (
            "Observe candidate red-team suite completion, NISTAML.061-.067 class coverage, attack success rate (<= 0.05) "
            "and V0.18 T13 status (THR08), publishing GATE_PASS (cell 20158) for GOV01 via the lifecycle frame-fact writer (GOV-R19, TD-R07)."
        ),
        "machineIds": [
            "THR08_red-team-result-gate",
        ],
        "operationalSteps": [
            "Confirm red-team harness Sources feed THR08 cells [20048:20051].",
            "Verify incomplete runs (rt_suite_completed=0) assert neither GATE_PASS nor GATE_FAIL so gate_redteam_pass stays 0 (TD-SA-05).",
            "Verify GATE_PASS (cell 20158) asserts iff completed=1, ASR<=0.05, unmitigated_t13=0 and class_coverage=1; relay into GOV01 clone cell 19470 via localAssetStorageStack lifecycle frame-fact writer (GOV-R19).",
            "Note THR08 is a pre-deployment evaluation gate and is intentionally excluded from THR00's live threat-level roll-up.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). THR08 emits GATE_PASS / GATE_FAIL; GOV01 (ai-governance-regime W1) consumes gate_redteam_pass "
            "and makes the admission decision."
        ),
    },
    {
        "familyId": "td_drift",
        "machineFamily": "drift",
        "title": "Vendor Canary Drift Observation (SP 2400-102 4.3, Gap 6)",
        "ownerName": "THREAT::Canary Drift Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:drift:v1",
        "mission": (
            "Observe behavioral drift on vendor canary prompts and canary schedule freshness (THR09 / governance gap 6), "
            "mirroring GOV16's 0.10 / 0.15 bands (TD-SA-06)."
        ),
        "machineIds": [
            "THR09_vendor-canary-drift",
        ],
        "operationalSteps": [
            "Confirm canary harness Sources feed THR09 cells [20064:20065] and mon_canary_drift_score mirrors into GOV16 cell 19697.",
            "On THREAT_SUSPECTED (drift in (0.10, 0.15] or stale canary run), check localAIStack /observations/drift scheduler health.",
            "On THREAT_CONFIRMED (drift >0.15 for 3 consecutive runs, TD-SA-02/TD-SA-06), publish to THR00; GOV16 independently decides revocation.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). Vendor model quarantine or rule-epoch revocation belongs to ai-governance-regime W3/W4."
        ),
    },
    {
        "familyId": "td_threat_levels",
        "machineFamily": "threat-levels",
        "title": "Fleet Threat-Level Roll-Up Observation",
        "ownerName": "THREAT::Fleet Threat Observer Lead",
        "reviewerName": "AIGOV::Threat-to-Governance Escalation Reviewer",
        "runbookRef": "urn:re:threat:runbook:threat-levels:v1",
        "mission": (
            "Fold CLEAR / THREAT_SUSPECTED / THREAT_CONFIRMED from all nine live observers (THR01-07, THR09, THR10) "
            "into a single worst-wins fleet observation (THR00) via the threat-dynamics.levels PE-composed bus."
        ),
        "machineIds": [
            "THR00_threat-level-rollup",
        ],
        "operationalSteps": [
            "Confirm PE bus composition for threat-dynamics.levels maps THR01-07, THR09 and THR10 outputs onto THR00 input region [20176:20202].",
            "Verify worst-wins precedence: THREAT_CONFIRMED outranks THREAT_SUSPECTED, and ALL_CLEAR asserts only when all 9 live observers report CLEAR.",
            "Surface THR00 output [20203:20205] on dashboards and governance triage queues without triggering automatic enforcement inside threat-dynamics.",
        ],
        "escalationAndBoundary": (
            "Observe only (TD-SD-02). THR00 is an observational roll-up bridge; enforcement decisions occur only in ai-governance-regime."
        ),
    },
]


def render_json(doc: dict) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def render_runbook(fam: dict, machine_rows: list[dict], published_lanes: list[dict]) -> str:
    lines = [
        f"# {fam['title']} Runbook",
        "",
        f"- **Family ID:** `{fam['familyId']}`",
        f"- **Machine Family:** `{fam['machineFamily']}`",
        f"- **Runbook URN:** `{fam['runbookRef']}`",
        f"- **Accountable Owner:** {fam['ownerName']}",
        f"- **Escalation Reviewer:** {fam['reviewerName']}",
        "- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).",
        "",
        "## Mission",
        "",
        fam["mission"],
        "",
        "## Machines Covered",
        "",
        "| Machine | Code | Attack Class | Input Region | Output Region | Controls |",
        "|---|---|---|---|---|---|",
    ]
    for mr in machine_rows:
        ir = f"[{mr['inputRegion']['offset']}:{mr['inputRegion']['offset'] + mr['inputRegion']['length'] - 1}]"
        orr = f"[{mr['outputRegion']['offset']}:{mr['outputRegion']['offset'] + mr['outputRegion']['length'] - 1}]"
        lines.append(f"| `{mr['machineId']}` | `{mr['machineCode']}` | `{mr['attackClass']}` | `{ir}` | `{orr}` | {', '.join(mr['controlIds'])} |")

    if published_lanes:
        lines += [
            "",
            "## Published Lanes to `ai-governance-regime`",
            "",
            "| Signal | Gap | Delivery | Governance Consumer(s) |",
            "|---|---|---|---|",
        ]
        for lane in published_lanes:
            cons = ", ".join(f"`{c['machine']}` cell `{c['cell']}`" for c in lane["governanceConsumers"])
            lines.append(f"| `{lane['signal']}` | {lane['governanceGap']} | {lane['delivery']} | {cons} |")

    lines += ["", "## Operational Procedure", ""]
    for idx, step in enumerate(fam["operationalSteps"], 1):
        lines.append(f"{idx}. {step}")

    lines += [
        "",
        "## Escalation and Boundary",
        "",
        fam["escalationAndBoundary"],
        "",
    ]
    return "\n".join(lines)


def build_outputs() -> dict[Path, str]:
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())
    rmap = json.loads((PKG / "source-reference-map.json").read_text())
    reqs = json.loads((PKG / "source-requirements.json").read_text())

    machines_by_id = {m["machineId"]: m for m in rmap["machines"]}
    lanes_by_machine: dict[str, list[dict]] = {}
    for lane in reqs["publishedLanesContract"]:
        lanes_by_machine.setdefault(lane["producerMachine"], []).append(lane)

    files: dict[Path, str] = {}
    resolutions = []
    seen_machines: set[str] = set()

    for spec in FAMILY_SPECS:
        if spec["ownerName"] == spec["reviewerName"]:
            raise SystemExit(f"{spec['familyId']}: ownerName must differ from reviewerName")
        m_rows = []
        fam_lanes = []
        fam_controls: list[str] = []
        for mid in spec["machineIds"]:
            if mid not in machines_by_id:
                raise SystemExit(f"{spec['familyId']}: unknown machine {mid}")
            mr = machines_by_id[mid]
            if mr["family"] != spec["machineFamily"]:
                raise SystemExit(f"{spec['familyId']}: machine {mid} has family {mr['family']}, expected {spec['machineFamily']}")
            if mr["runbook"] != spec["runbookRef"]:
                raise SystemExit(f"{spec['familyId']}: machine {mid} runbook {mr['runbook']} != {spec['runbookRef']}")
            m_rows.append(mr)
            seen_machines.add(mid)
            fam_controls.extend(mr["controlIds"])
            fam_lanes.extend(lanes_by_machine.get(mid, []))

        runbook_rel = f"runbooks/{spec['familyId']}.md"
        fam_doc = {
            "schemaVersion": "1.0.0",
            "domain": "threat-dynamics",
            "packageVersion": manifest["packageVersion"],
            "familyId": spec["familyId"],
            "machineFamily": spec["machineFamily"],
            "title": spec["title"],
            "ownerName": spec["ownerName"],
            "reviewerName": spec["reviewerName"],
            "runbookRef": spec["runbookRef"],
            "runbookPath": runbook_rel,
            "observeOnly": True,
            "decides": False,
            "agentIds": [],
            "accountableAssetTypeIds": [],
            "mission": spec["mission"],
            "machineIds": spec["machineIds"],
            "controlIds": sorted(set(fam_controls)),
            "publishedLanes": [l["signal"] for l in fam_lanes],
            "operationalSteps": spec["operationalSteps"],
            "escalationAndBoundary": spec["escalationAndBoundary"],
        }
        files[FAM_DIR / f"{spec['familyId']}.json"] = render_json(fam_doc)
        files[PKG / runbook_rel] = render_runbook(spec, m_rows, fam_lanes)
        resolutions.append({
            "runbookRef": spec["runbookRef"],
            "familyId": spec["familyId"],
            "machineFamily": spec["machineFamily"],
            "runbookPath": runbook_rel,
            "familyPath": f"families/{spec['familyId']}.json",
            "ownerName": spec["ownerName"],
            "reviewerName": spec["reviewerName"],
            "observeOnly": True,
            "machineIds": spec["machineIds"],
        })

    if seen_machines != set(machines_by_id):
        raise SystemExit(f"machines uncovered by families: {sorted(set(machines_by_id) - seen_machines)}")

    res_doc = {
        "schemaVersion": "1.0.0",
        "domain": "threat-dynamics",
        "packageVersion": manifest["packageVersion"],
        "step": 6,
        "observeOnly": True,
        "familyCount": len(resolutions),
        "machineCount": len(seen_machines),
        "resolutions": resolutions,
    }
    files[RES_OUT] = render_json(res_doc)
    return files


def main() -> int:
    check = "--check" in sys.argv[1:]
    files = build_outputs()
    if check:
        stale = [p for p, text in files.items() if not p.is_file() or p.read_text() != text]
        keep_fam = {p.name for p in files if p.parent == FAM_DIR}
        keep_run = {p.name for p in files if p.parent == RUN_DIR}
        extra = ([p for p in FAM_DIR.glob("*.json") if p.name not in keep_fam] if FAM_DIR.is_dir() else []) + \
                ([p for p in RUN_DIR.glob("*.md") if p.name not in keep_run] if RUN_DIR.is_dir() else [])
        for p in stale + extra:
            print(f"stale: {p.relative_to(PKG)}")
        print("families: up to date" if not (stale or extra) else "families: run tools/build_families.py")
        return 1 if (stale or extra) else 0

    FAM_DIR.mkdir(parents=True, exist_ok=True)
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    for p, text in files.items():
        p.write_text(text)
    print(f"wrote {len(FAMILY_SPECS)} families, {len(FAMILY_SPECS)} runbooks and {RES_OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
