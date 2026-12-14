#!/usr/bin/env python3
"""Build Step 6 accountable governance families, runbooks and runbook-resolution.json.

    python3 tools/build_families.py            # write families/, runbooks/ and runbook-resolution.json
    python3 tools/build_families.py --check    # fail if any written file differs from a fresh build

Produces one accountable family and one operational runbook per workflow (W1-W7)
following the ifrs-accounting Step 6 pattern (GOV-SD-03, PACKAGE_STATUS.md Step 6),
dynamically cross-checked against:
  * agentic-workflow-contract.json (W1-W7)
  * document-asset-catalog.json and document-dependencies.json (21 asset types)
  * source-requirements.json and source-reference-map.json (24 controls, 18 machines)
  * agent-candidates/ai-governance-regime/*.agent.json (16 runtime-neutral behaviors)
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
        "familyId": "aigov_w1_domain_admission",
        "workflowId": "W1",
        "title": "Domain Admission Stewardship",
        "ownerName": "AIGOV::Domain Admission Lead",
        "reviewerName": "AIGOV::Independent Risk & Legal Reviewer",
        "runbookRef": "urn:re:aigov:runbook:w1-domain-admission:v1",
        "mission": (
            "Coordinate task-sufficiency analysis, ISO/IEC 42005 impact assessment, EU AI Act Art. 27 FRIA, "
            "high-risk bias audit and AIBOM pinning for every candidate domain entering scripts/approve-domain.sh."
        ),
        "machineIds": [
            "GOV01_impact-dossier-lifecycle",
            "GOV02_task-sufficiency-gate",
            "GOV03_socio-technical-bias-audit",
            "GOV05_aibom-provenance-pin",
            "GOV11_human-review-anti-bias-gate",
        ],
        "agentIds": [
            "aigov-hazard-sufficiency-analyst",
            "aigov-bias-audit-preparer",
            "aigov-aibom-assembler",
            "aigov-dossier-preparer",
            "aigov-diff-renderer",
        ],
        "accountableAssetTypeIds": [
            "TASK-SUFFICIENCY-ANALYSIS",
            "IMPACT-ASSESSMENT",
            "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT",
            "BIAS-AUDIT",
            "TASK-SUFFICIENCY-DOSSIER",
            "AIBOM",
        ],
        "operationalSteps": [
            "Open a W1 admission frame triggered by req_domain_admit (or W7 renewal).",
            "Run GOV02 (aigov-hazard-sufficiency-analyst) to verify every declared hazard is fiber-saturated or exposure-bounded (Proposition 1); halt on hazard_gaps.",
            "Run GOV03 (aigov-bias-audit-preparer) for high-risk domains (comp_high_risk_domain=1); non-high-risk domains pass as exempt.",
            "Run GOV05 (aigov-aibom-assembler) to pin foundation model digests, quantizations, optional tap/SAE dictionaries and all five voting runtimes.",
            "Run GOV01 (aigov-dossier-preparer) to assemble the impact assessment, Art. 27 FRIA and signed dossier; leave unsupported sections explicitly unresolved.",
            "Run GOV11 (aigov-diff-renderer) so a distinct human reviewer inspects the canonical diff and satisfies dwell (DWELL=2 steps) before resuming the approval continuation (T15).",
            "Reject immediately on lane_re_pinned (T16), lane_stale, blind approval or unresolved required sections.",
        ],
        "failureAndRecovery": (
            "If any upstream document is re-pinned (T16) or the frame goes stale, GOV01 escapes to rework and "
            "downstream assets become STALE; open a revised frame revision rather than overriding an expired continuation."
        ),
    },
    {
        "familyId": "aigov_w2_rule_epoch_promotion",
        "workflowId": "W2",
        "title": "Rule-Epoch Promotion Stewardship",
        "ownerName": "AIGOV::Rule Epoch Promotion Lead",
        "reviewerName": "AIGOV::Multi-Unit Approval Quorum (Risk, Engineering, Legal)",
        "runbookRef": "urn:re:aigov:runbook:w2-rule-epoch-promotion:v1",
        "mission": (
            "Gate every rule-epoch swap (scripts/approve-domain.sh deploy) on sandbox near-miss replay, 5-of-5 voter parity, "
            "proven-rule-set memorialization (GOV-SD-32), pinned AIBOM and diverse human approval quorum dwell."
        ),
        "machineIds": [
            "GOV04_rule-epoch-promotion",
            "GOV05_aibom-provenance-pin",
            "GOV06_quorum-consensus-monitor",
            "GOV11_human-review-anti-bias-gate",
        ],
        "agentIds": [
            "aigov-replay-analyst",
            "aigov-aibom-assembler",
            "aigov-quorum-bundle-assembler",
            "aigov-near-miss-triage",
            "aigov-diff-renderer",
        ],
        "accountableAssetTypeIds": [
            "CANDIDATE-RULE-SET",
            "REPLAY-REPORT",
            "PARITY-CERTIFICATE",
            "PROVEN-RULE-SET",
            "QUORUM-LEDGER",
        ],
        "operationalSteps": [
            "Open a W2 rule-epoch frame holding the provisional CANDIDATE-RULE-SET in the frame return (never in the POD, GOV-SD-32).",
            "Dispatch aigov-replay-analyst (GOV04) to replay candidate rules over near-miss K-lines in a sandbox universe and record REPLAY-REPORT.",
            "Verify PARITY-CERTIFICATE establishes 5-of-5-unanimous agreement (C++, LSP, Scala, Rust, Go; CI#839) and sets gate_5of5_parity=1.",
            "Only after REPLAY_PASS and PARITY_MAINTAINED, dispatch aigov-near-miss-triage (pod.write scoped to proven sets, GOV-SD-32) to memorialize PROVEN-RULE-SET in the POD; proven-same-bytes SHACL rule enforces byte identity.",
            "Verify GOV05 pins the epoch AIBOM (gate_aibom_pinned=1).",
            "Dispatch aigov-quorum-bundle-assembler (GOV06) to canonicalize the bundle pointing at PROVEN-RULE-SET and collect distinct Risk, Engineering and Legal signatures (no preparer among signers, GOV-SA-18).",
            "Park GOV04 in S2_AwaitingQuorum through dwell (DWELL=2 steps) with rendered diff (GOV11) before permitting promotion; halt immediately on re-pin, staleness, parity loss or self-signer violation.",
        ],
        "failureAndRecovery": (
            "Meta-governance runs at zero exposure budget (mu=0). If signers are unreachable during a genuine emergency, "
            "never bypass GOV04; invoke W6 break-glass (GOV15) which queues mandatory post-hoc W2 ratification within the 4-hour lease."
        ),
    },
    {
        "familyId": "aigov_w3_runtime_assurance",
        "workflowId": "W3",
        "title": "Runtime Assurance & Watchdog Stewardship",
        "ownerName": "AIGOV::Runtime Safety Operations Lead",
        "reviewerName": "AIGOV::Distinct Incident Containment Operator",
        "runbookRef": "urn:re:aigov:runbook:w3-runtime-assurance:v1",
        "mission": (
            "Operate continuous runtime watchdogs for conserved exposure budgets (GOV07), latency drift (GOV08), "
            "near-miss K-line backlogs (GOV09), cross-domain delegation caps (GOV16) and domain verdict folding (GOV00)."
        ),
        "machineIds": [
            "GOV00_governance-verdict-aggregator",
            "GOV07_exposure-budget-watchdog",
            "GOV08_latency-gate-sentinel",
            "GOV09_near-miss-backlog-enforcer",
            "GOV16_cross-domain-delegation-cap",
        ],
        "agentIds": [
            "aigov-incident-triage",
            "aigov-near-miss-triage",
            "aigov-delegation-clamp",
        ],
        "accountableAssetTypeIds": [
            "INCIDENT-TRIAGE-SUMMARY",
            "NEAR-MISS-CLASSIFICATION",
        ],
        "operationalSteps": [
            "Monitor continuous Sources through the shared extension corpus (including threat-dynamics published lanes mon_canary_drift_score and mon_xdomain_mu_agg).",
            "On approach-band or sustained breach (debounce=3 steps for GOV07/GOV08/GOV16, 2 steps for GOV09), open a W3 episode frame (GOV-SD-31).",
            "Dispatch aigov-incident-triage (GOV07/GOV16) to write INCIDENT-TRIAGE-SUMMARY into the frame return and report confirmed_harm (advise-only, no pod.write).",
            "Dispatch aigov-near-miss-triage (GOV09) to classify near-miss K-lines into NEAR-MISS-CLASSIFICATION and optionally draft a provisional CANDIDATE-RULE-SET for W2.",
            "On GOV16 approach/breach, dispatch aigov-delegation-clamp (supervised-act) to clamp A2A delegation depth after operator approval.",
            "Hold SR latches (GOV07, GOV09, GOV16) as closed automaton state (GOV-SA-24) until all release conditions are satisfied AND a distinct operator approves release.",
            "Aggregate fixture verdicts through GOV00 (HALT_PROMOTION and REVOKE_EPOCH veto any PERMIT_DEPLOY; TRIGGER_INCIDENT opens W5).",
        ],
        "failureAndRecovery": (
            "Latched watchdogs never auto-clear on a single nominal sample. Confirmed in-bounds harm (mon_t13_incident_cnt > 0) "
            "escalates directly to W5 (GOV12) for containment, fail-safe vector enforcement (s_safe) and statutory notice drafting."
        ),
    },
    {
        "familyId": "aigov_w4_egress_transparency",
        "workflowId": "W4",
        "title": "Egress Transparency & Anti-Bias Review Stewardship",
        "ownerName": "AIGOV::Egress & Transparency Lead",
        "reviewerName": "AIGOV::Distinct Release Approver",
        "runbookRef": "urn:re:aigov:runbook:w4-egress-transparency:v1",
        "mission": (
            "Enforce EU AI Act Art. 50 machine-readable AI provenance on outbound external A2A/MCP messages (GOV10) "
            "and canonical diff rendering with dwell on every human approval step (GOV11)."
        ),
        "machineIds": [
            "GOV10_synthetic-transparency-gate",
            "GOV11_human-review-anti-bias-gate",
        ],
        "agentIds": [
            "aigov-egress-provenance-tagger",
            "aigov-diff-renderer",
        ],
        "accountableAssetTypeIds": [
            "EGRESS-PROVENANCE-LOG",
        ],
        "operationalSteps": [
            "On req_egress=1 at the A2A/MCP boundary, evaluate GOV10: internal messages (egress_external_comm=0) or already marked external messages (egress_art50_marked=1) permit release.",
            "For unmarked external messages, hold outbound delivery and dispatch aigov-egress-provenance-tagger to attach machine-readable Art. 50 provenance or keep the message held for human disposition.",
            "Record every GOV10 decision asynchronously in EGRESS-PROVENANCE-LOG via localAssetStorageStack POST /egress (GOV-SD-28, off the release critical path).",
            "For every approving workflow (W1, W2, W5, W6), run GOV11 deterministic diff renderer (aigov-diff-renderer) and verify lane_diff_rendered=1 through dwell before accepting human approval.",
        ],
        "failureAndRecovery": (
            "If provenance tagging fails, GOV10 holds the outbound message fail-closed (HALT_PROMOTION/REWORK). "
            "If the lifecycle POST /egress write fails after release, flag the gap per GOV-SD-28 until engine-side WAL (GOV-R26) closes the durability window."
        ),
    },
    {
        "familyId": "aigov_w5_incident_and_audit",
        "workflowId": "W5",
        "title": "Serious Incident Response & Auditor Evidence Pack Stewardship",
        "ownerName": "AIGOV::Incident & Audit Evidence Lead",
        "reviewerName": "AIGOV::Chief Risk Officer / Independent Audit Signer",
        "runbookRef": "urn:re:aigov:runbook:w5-incident-and-audit:v1",
        "mission": (
            "Contain and archive serious incidents (GOV12), maintain the ISO/IEC 42001 Statement of Applicability, "
            "and assemble sealed RFC 8785 / Ed25519 auditor evidence packs (GOV13) for releases and external Stage 2 audits."
        ),
        "machineIds": [
            "GOV00_governance-verdict-aggregator",
            "GOV12_serious-incident-responder",
            "GOV13_control-crosswalk-assembler",
            "GOV11_human-review-anti-bias-gate",
        ],
        "agentIds": [
            "aigov-incident-responder",
            "aigov-control-crosswalk-assembler",
            "aigov-diff-renderer",
        ],
        "accountableAssetTypeIds": [
            "INCIDENT-ARCHIVE",
            "SERIOUS-INCIDENT-NOTICE",
            "CONTINUATION-RECEIPT-LEDGER",
            "STATEMENT-OF-APPLICABILITY",
            "AUDITOR-EVIDENCE-PACK",
        ],
        "operationalSteps": [
            "On GOV00 TRIGGER_INCIDENT or confirmed harm, open a W5 incident frame: contain offending domains, export K-line bundles into INCIDENT-ARCHIVE, and draft SERIOUS-INCIDENT-NOTICE via aigov-incident-responder (GOV12) with explicit statutory deadline basis.",
            "Obtain distinct human approval to file the external notice and close the incident frame; flag OVERDUE if the clock expires before approval.",
            "On release or audit request (req_audit_pack_seal=1), verify gate_5of5_parity=1, gate_aibom_pinned=1 and comp_iso42005_signed=1.",
            "Dispatch aigov-control-crosswalk-assembler (GOV13) to assemble STATEMENT-OF-APPLICABILITY and AUDITOR-EVIDENCE-PACK linking all seven pinned receipts (dossier, AIBOM, CONTINUATION-RECEIPT-LEDGER, QUORUM-LEDGER, PARITY-CERTIFICATE, EGRESS-PROVENANCE-LOG, INCIDENT-ARCHIVE) under {podBase}/audit/audit-pack-{epochId}.jsonld (GOV-SD-26).",
            "Render canonical diff (GOV11), satisfy dwell and seal with distinct human sign-off; external ISO/IEC 42006 auditors verify signatures, SHACL shapes and 5-of-5 replay independently.",
        ],
        "failureAndRecovery": (
            "Never fabricate missing receipts or placeholder signatures: missing_receipts=1 escapes GOV13 to REWORK. "
            "Evidence pack sealing proves internal evidence integrity, never external ISO/IEC 42001 certification."
        ),
    },
    {
        "familyId": "aigov_w6_hardening_emergency",
        "workflowId": "W6",
        "title": "Hardening, Break-Glass & Key Revocation Stewardship",
        "ownerName": "AIGOV::Security Hardening & PKI Lead",
        "reviewerName": "AIGOV::Dual Root-Token Holders & Quorum Signers",
        "runbookRef": "urn:re:aigov:runbook:w6-hardening-emergency:v1",
        "mission": (
            "Guarantee reflexive anti-deadlock recovery when normal quorum paths are impaired (GOV15 break-glass) "
            "and execute immediate continuation invalidation and keyring rotation on signer key compromise (GOV17)."
        ),
        "machineIds": [
            "GOV15_break-glass-emergency-override",
            "GOV17_quorum-key-revocation-lifecycle",
            "GOV11_human-review-anti-bias-gate",
        ],
        "agentIds": [
            "aigov-break-glass-coordinator",
            "aigov-key-rotation-coordinator",
            "aigov-diff-renderer",
        ],
        "accountableAssetTypeIds": [
            "EMERGENCY-EPOCH-RECORD",
            "QUORUM-KEYRING",
        ],
        "operationalSteps": [
            "Break-glass activation (GOV15): require attested sources (gate_source_slsa_attested=1), clean keyring (lane_quorum_integrity_ok=1), distinct principal and two distinct root hardware token holders (ttlSeconds <= 14400 s, max 4 hours).",
            "Dispatch aigov-break-glass-coordinator (pod.write, GOV-SD-30) to record EMERGENCY-EPOCH-RECORD, open the bounded emergency epoch (PERMIT_DEPLOY + mandatory TRIGGER_INCIDENT trail) and immediately queue a post-hoc W2 ratification frame.",
            "Ratify within the 4-hour lease once 5-of-5 parity (gate_5of5_parity=1) and approval quorum (quorum_valid=1) complete; if the lease expires (lane_stale=1) or a document is re-pinned (lane_re_pinned=1), immediately REVOKE_EPOCH and HALT_PROMOTION — never extend an expired lease.",
            "Key revocation (GOV17): on CRL/compromise event, dispatch aigov-key-rotation-coordinator to invalidate every parked continuation signed by the revoked principal across W1/W2/W5/W6 and prepare a rotated QUORUM-KEYRING preserving active Risk, Engineering and Legal diversity.",
            "Render diff (GOV11) and require quorum approval of the rotated keyring before restoring lane_quorum_integrity_ok=1.",
        ],
        "failureAndRecovery": (
            "Anti-deadlock guarantee: because ai-governance-regime is reflexive and governs its own epochs, "
            "GOV15 prevents a governance defect from blocking an emergency patch (fail-closed never becomes fail-forever), "
            "while the hard 4-hour lease and mandatory W2 ratification prevent permanent bypass."
        ),
    },
    {
        "familyId": "aigov_w7_recertification",
        "workflowId": "W7",
        "title": "Annual Recertification Stewardship",
        "ownerName": "AIGOV::Continuous Governance & Renewal Lead",
        "reviewerName": "AIGOV::Domain Admission Reviewer (via W1)",
        "runbookRef": "urn:re:aigov:runbook:w7-recertification:v1",
        "mission": (
            "Prevent corpus admission from becoming a one-time event by tracking recertification TTLs for every admitted "
            "domain (including ai-governance-regime itself) and opening timely W1 renewal frames (GOV14)."
        ),
        "machineIds": [
            "GOV14_periodic-recertification-timer",
        ],
        "agentIds": [
            "aigov-renewal-scheduler",
        ],
        "accountableAssetTypeIds": [],
        "operationalSteps": [
            "Track mon_recert_ttl_rem derived from domains/approvals/<domain>/ and domain approval tags.",
            "When TTL drops into the renewal window (0 < mon_recert_ttl_rem <= 0.15), GOV14 emits APPROACH + AGENT_REQUESTED and dispatches aigov-renewal-scheduler.",
            "aigov-renewal-scheduler opens a W1 renewal admission frame carrying the domain's last approved TASK-SUFFICIENCY-DOSSIER as base revision and records the renewal in the W1 frame return (GOV-SD-31).",
            "If TTL reaches 0 (mon_recert_ttl_rem=0), GOV14 latches REVOKE_EPOCH (and OVERDUE if expired without an open renewal window).",
            "Release the GOV14 latch only when the W1 renewal completes with a renewed TTL (> 0.15) AND operator_approved=1.",
        ],
        "failureAndRecovery": (
            "An expired domain stays revoked until re-admitted through W1; never reset mon_recert_ttl_rem manually without a signed W1 renewal frame."
        ),
    },
]


def render_json(obj: dict) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def build() -> dict[Path, str]:
    wf_doc = json.loads((PKG / "agentic-workflow-contract.json").read_text())
    cat_doc = json.loads((PKG / "document-asset-catalog.json").read_text())
    dep_doc = json.loads((PKG / "document-dependencies.json").read_text())
    req_doc = json.loads((PKG / "source-requirements.json").read_text())
    map_doc = json.loads((PKG / "source-reference-map.json").read_text())

    wf_by_id = {w["id"]: w for w in wf_doc["workflows"]}
    cat_by_id = {t["assetTypeId"]: t for t in cat_doc["assetTypes"]}
    map_by_id = {m["machineId"]: m for m in map_doc["machines"]}
    ctl_by_id = {c["id"]: c for c in req_doc["controls"]}
    deps_by_down: dict[str, list[str]] = {}
    for e in dep_doc["edges"]:
        deps_by_down.setdefault(e["downstream"], []).append(e["upstream"])

    outputs: dict[Path, str] = {}
    res_workflows = {}
    res_machines: dict[str, list[str]] = {}
    res_agents: dict[str, list[str]] = {}
    res_assets: dict[str, str] = {}

    for spec in FAMILY_SPECS:
        wid = spec["workflowId"]
        wf = wf_by_id[wid]
        ctls = sorted({cid for mid in spec["machineIds"] for cid in map_by_id[mid]["controlIds"]})
        asset_workflows = []
        for aid in spec["accountableAssetTypeIds"]:
            a = cat_by_id[aid]
            asset_workflows.append({
                "assetTypeId": aid,
                "storage": a["storage"],
                "schemaPath": a["schema"]["path"],
                "templatePath": a["template"]["path"],
                "dependencies": sorted(deps_by_down.get(aid, [])),
                "approval": a["approval"],
            })

        fam_obj = {
            "schemaVersion": "1.0.0",
            "familyId": spec["familyId"],
            "workflowId": wid,
            "title": spec["title"],
            "ownerName": spec["ownerName"],
            "reviewerName": spec["reviewerName"],
            "identityBinding": "role-and-webid-distinct-principal",
            "runbookRef": spec["runbookRef"],
            "runbookPath": f"runbooks/{spec['familyId']}.md",
            "mission": spec["mission"],
            "governs": wf["governs"],
            "gate": wf["gate"],
            "frameContract": wf["frame"],
            "openedBy": wf["openedBy"],
            "machineIds": spec["machineIds"],
            "agentIds": spec["agentIds"],
            "accountableAssetTypeIds": spec["accountableAssetTypeIds"],
            "controlIds": ctls,
            "assetWorkflows": asset_workflows,
            "operationalSteps": spec["operationalSteps"],
            "failureAndRecovery": spec["failureAndRecovery"],
            "crossFamilyPolicy": (
                "Each governed asset type has one primary accountable family; shared review (GOV11) and "
                "verdict aggregation (GOV00) operate strictly through frames, continuations and declared buses."
            ),
            "autonomyBoundary": (
                "Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; "
                "no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27)."
            ),
            "adapterStatus": "CANDIDATES_BUILT_NOT_ADMITTED",
        }
        outputs[FAM_DIR / f"{spec['familyId']}.json"] = render_json(fam_obj)

        # Render Markdown operational runbook
        md_lines = [
            f"# {spec['familyId']}: {spec['title']} ({wid})",
            "",
            f"- **Workflow:** `{wid}` — {wf['title']}",
            f"- **Accountable role:** {spec['ownerName']}",
            f"- **Independent reviewer:** {spec['reviewerName']} (`approver != preparer`, T15)",
            f"- **Runbook URN:** `{spec['runbookRef']}`",
            f"- **Frame contract:** {wf['frame']}",
            f"- **Opened by:** {wf['openedBy']}",
            f"- **Governs:** {wf['governs']}",
            f"- **Gate:** {wf['gate']}",
            "",
            "## Mission",
            "",
            spec["mission"],
            "",
            "## Scope: Machines, Agents and Controls",
            "",
            f"- **Machines ({len(spec['machineIds'])}):** " + ", ".join(f"`{m}`" for m in spec["machineIds"]),
            f"- **Agents ({len(spec['agentIds'])}):** " + ", ".join(f"`{a}`" for a in spec["agentIds"]),
            f"- **Pinned controls ({len(ctls)}):** " + ", ".join(f"`{cid}` ({ctl_by_id[cid]['frameworkId']} {ctl_by_id[cid]['reference']})" for cid in ctls),
            "",
            "## Accountable Governed Assets",
            "",
        ]
        if asset_workflows:
            md_lines += [
                "| Asset Type | Storage | Schema | Upstream Dependencies | Approval |",
                "|---|---|---|---|---|",
            ]
            for aw in asset_workflows:
                deps_str = ", ".join(f"`{d}`" for d in aw["dependencies"]) or "none"
                md_lines.append(
                    f"| `{aw['assetTypeId']}` | `{aw['storage']}` | `{aw['schemaPath']}` | {deps_str} | {aw['approval']} |"
                )
        else:
            md_lines.append("Opens a W1 renewal admission frame carrying the target domain's prior approved `TASK-SUFFICIENCY-DOSSIER`; holds no standalone POD document type of its own.")

        md_lines += [
            "",
            "## Operational Procedure",
            "",
            *[f"{idx}. {step}" for idx, step in enumerate(spec["operationalSteps"], start=1)],
            "",
            "## Failure, Staleness & Recovery Guardrails",
            "",
            spec["failureAndRecovery"],
            "",
            "## Autonomy & T15 Boundary",
            "",
            fam_obj["autonomyBoundary"],
            "",
        ]
        outputs[RUN_DIR / f"{spec['familyId']}.md"] = "\n".join(md_lines)

        res_workflows[wid] = {
            "familyId": spec["familyId"],
            "familyPath": f"families/{spec['familyId']}.json",
            "runbookPath": f"runbooks/{spec['familyId']}.md",
            "runbookRef": spec["runbookRef"],
        }
        for mid in spec["machineIds"]:
            res_machines.setdefault(mid, []).append(spec["familyId"])
        for aid in spec["agentIds"]:
            res_agents.setdefault(aid, []).append(spec["familyId"])
        for asset_id in spec["accountableAssetTypeIds"]:
            assert asset_id not in res_assets, f"duplicate accountable owner for {asset_id}"
            res_assets[asset_id] = spec["familyId"]

    res_obj = {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "builtBy": "tools/build_families.py",
        "counts": {
            "families": len(FAMILY_SPECS),
            "runbooks": len(FAMILY_SPECS),
            "workflowsCovered": len(res_workflows),
            "machinesCovered": len(res_machines),
            "agentsCovered": len(res_agents),
            "assetTypesCovered": len(res_assets),
        },
        "byWorkflow": res_workflows,
        "byMachine": dict(sorted(res_machines.items())),
        "byAgent": dict(sorted(res_agents.items())),
        "byAssetType": dict(sorted(res_assets.items())),
    }
    outputs[RES_OUT] = render_json(res_obj)
    return outputs


def main() -> int:
    out = build()
    if "--check" in sys.argv[1:]:
        stale = sorted(str(p.relative_to(PKG)) for p, txt in out.items() if not p.exists() or p.read_text() != txt)
        managed = {p.resolve() for p in out}
        extra = sorted(
            str(p.relative_to(PKG))
            for d in (FAM_DIR, RUN_DIR) if d.is_dir()
            for p in d.glob("*") if p.is_file() and p.name != ".DS_Store" and p.resolve() not in managed
        )
        if stale or extra:
            print("FAIL: families/runbooks not reproducible: " + ", ".join(stale + [f"{e} (extra)" for e in extra]))
            return 1
        print(f"PASS: families and runbooks reproducible ({len(out)} files)")
        return 0
    for p, txt in out.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt)
    print(f"wrote {len(FAMILY_SPECS)} families, {len(FAMILY_SPECS)} runbooks and {RES_OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
