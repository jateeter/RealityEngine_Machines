#!/usr/bin/env python3
"""Build Step 8 deterministic synthetic acceptance suite for ai-governance-regime.

    python3 tools/build_acceptance.py            # write acceptance/acceptance-cases.json
    python3 tools/build_acceptance.py --check    # fail if written file differs from a fresh build

Complements acceptance/contract-fixtures/ (31 JSON/SHACL contract fixtures) and
acceptance/live-run-2026-11-27*.json with explicit positive, negative and
boundary machine-acceptance cases covering all 18 governance machines
(GOV00..GOV17), all 7 workflows (W1..W7), 5-of-5 parity gating, DWELL=2 human
review, DEBOUNCE=3 watchdogs, T15/T16 invariants, Art. 50/73 gates, break-glass
4-hour lease expiry, keyring rotation, and threat-dynamics published-lane
alignment.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
ACC_OUT = PKG / "acceptance" / "acceptance-cases.json"
TD_SOURCES = PKG.parent / "threat-dynamics" / "threat-sources.json"


def load_bm():
    spec = importlib.util.spec_from_file_location("aigov_build_machines", PKG / "tools" / "build_machines.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def vec(bm, machine_def, overrides: dict[str, float]) -> list[float]:
    names, _ = bm.layout(machine_def)
    return [float(overrides.get(sig, 0.0)) for sig in names]


def agg_vec(bm, ones: list[str]) -> list[float]:
    prods = [m for m in bm.MACHINES if m["kind"] == "fixture"]
    names = [f"{p['stem'][:5]}.{v}" for p in prods for v in bm.VERDICTS]
    return [1.0 if n in ones else 0.0 for n in names]


def build_cases() -> dict:
    bm = load_bm()
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())
    td_sources = json.loads(TD_SOURCES.read_text())
    gov_sources = json.loads((PKG / "governance-sources.json").read_text())
    gov_by_sig = {s["signal"]: s for s in gov_sources["signals"]}

    by_id = {m["stem"]: m for m in bm.MACHINES}
    machine_docs = {
        json.loads(p.read_text())["machine"]["id"]: json.loads(p.read_text())["machine"]
        for p in sorted((PKG / "machines").glob("*.json"))
    }

    gov01 = by_id["GOV01_impact-dossier-lifecycle"]
    gov02 = by_id["GOV02_task-sufficiency-gate"]
    gov03 = by_id["GOV03_socio-technical-bias-audit"]
    gov04 = by_id["GOV04_rule-epoch-promotion"]
    gov05 = by_id["GOV05_aibom-provenance-pin"]
    gov06 = by_id["GOV06_quorum-consensus-monitor"]
    gov07 = by_id["GOV07_exposure-budget-watchdog"]
    gov08 = by_id["GOV08_latency-gate-sentinel"]
    gov09 = by_id["GOV09_near-miss-backlog-enforcer"]
    gov10 = by_id["GOV10_synthetic-transparency-gate"]
    gov11 = by_id["GOV11_human-review-anti-bias-gate"]
    gov12 = by_id["GOV12_serious-incident-responder"]
    gov13 = by_id["GOV13_control-crosswalk-assembler"]
    gov14 = by_id["GOV14_periodic-recertification-timer"]
    gov15 = by_id["GOV15_break-glass-emergency-override"]
    gov16 = by_id["GOV16_cross-domain-delegation-cap"]
    gov17 = by_id["GOV17_quorum-key-revocation-lifecycle"]

    gov01_parked = {
        "req_domain_admit": 1, "lane_in_workflow": 1, "lane_re_pinned": 0, "lane_approved": 0, "lane_stale": 0,
        "prep_completed": 1, "sections_unresolved": 0, "lane_diff_rendered": 1,
        "comp_iso42005_signed": 1, "comp_eu_fria_signed": 1, "gate_redteam_pass": 1, "gate_source_slsa_attested": 1,
    }
    gov04_parked = {
        "req_epoch_swap": 1, "gate_5of5_parity": 1, "lane_in_workflow": 1, "lane_re_pinned": 0, "lane_stale": 0,
        "replay_completed": 1, "replay_pass": 1, "gate_aibom_pinned": 1, "quorum_valid": 0,
    }
    gov13_parked = {
        "req_audit_pack_seal": 1, "gate_5of5_parity": 1, "gate_aibom_pinned": 1, "comp_iso42005_signed": 1,
        "lane_in_workflow": 1, "lane_re_pinned": 0, "lane_approved": 0, "lane_stale": 0,
        "pack_assembled": 1, "missing_receipts": 0, "lane_diff_rendered": 1,
    }
    gov15_open = {
        "req_epoch_swap": 1, "gate_source_slsa_attested": 1, "lane_in_workflow": 1, "lane_re_pinned": 0,
        "lane_stale": 0, "emergency_open": 1, "ratification_queued": 1, "lane_quorum_integrity_ok": 1,
        "lane_principal_distinct": 1, "quorum_valid": 0,
    }
    gov17_parked = {
        "lane_in_workflow": 1, "lane_approved": 0, "lane_stale": 0, "invalidation_done": 1, "keyring_ready": 1,
        "lane_quorum_integrity_ok": 1,
    }

    raw_specs = [
        # --- W1 Domain Admission ---
        ("aigov-acc-w1-gov01-admit-with-dwell", "positive", "W1", "GOV01_impact-dossier-lifecycle",
         "Full W1 admission with gate_redteam_pass=1, DWELL=2 parked steps and distinct human approval asserts PERMIT_DEPLOY.",
         [vec(bm, gov01, gov01_parked),
          vec(bm, gov01, gov01_parked),
          vec(bm, gov01, {**gov01_parked, "lane_approved": 1, "lane_principal_distinct": 1})],
         ["PARKED", "PERMIT_DEPLOY"], ["HALT_PROMOTION", "REWORK"]),
        ("aigov-acc-w1-gov01-blind-approval-blocked", "negative", "W1", "GOV01_impact-dossier-lifecycle",
         "Approving without rendered diff (lane_diff_rendered=0) halts promotion.",
         [vec(bm, gov01, {"lane_in_workflow": 1, "lane_approved": 0, "lane_diff_rendered": 0}),
          vec(bm, gov01, {"lane_in_workflow": 1, "lane_approved": 1, "lane_diff_rendered": 0})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),
        ("aigov-acc-w1-gov01-repin-t16-rework", "negative", "W1", "GOV01_impact-dossier-lifecycle",
         "Re-pinning a document while parked (T16) triggers HALT_PROMOTION and REWORK.",
         [vec(bm, gov01, gov01_parked),
          vec(bm, gov01, {**gov01_parked, "lane_re_pinned": 1})],
         ["HALT_PROMOTION", "REWORK"], ["PERMIT_DEPLOY"]),
        ("aigov-acc-w1-gov01-missing-redteam-gate", "boundary", "W1", "GOV01_impact-dossier-lifecycle",
         "Without threat-dynamics gate_redteam_pass=1, GOV01 never parks for approval or permits deploy.",
         [vec(bm, gov01, {**gov01_parked, "gate_redteam_pass": 0}),
          vec(bm, gov01, {**gov01_parked, "gate_redteam_pass": 0}),
          vec(bm, gov01, {**gov01_parked, "gate_redteam_pass": 0, "lane_approved": 1, "lane_principal_distinct": 1})],
         [], ["PARKED", "PERMIT_DEPLOY"]),

        ("aigov-acc-w1-gov02-sufficient", "positive", "W1", "GOV02_task-sufficiency-gate",
         "Completed hazard analysis with hazards_sufficient=1 and hazard_gaps=0 permits deploy.",
         [vec(bm, gov02, {"req_domain_admit": 1, "lane_in_workflow": 1, "lane_step_running": 1, "analysis_completed": 0}),
          vec(bm, gov02, {"req_domain_admit": 1, "lane_in_workflow": 1, "analysis_completed": 1, "hazards_sufficient": 1, "hazard_gaps": 0})],
         ["AGENT_REQUESTED", "PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w1-gov02-hazard-gaps-halt", "negative", "W1", "GOV02_task-sufficiency-gate",
         "Unmitigated hazard_gaps=1 halts admission.",
         [vec(bm, gov02, {"req_domain_admit": 1, "lane_in_workflow": 1, "lane_step_running": 1, "analysis_completed": 0}),
          vec(bm, gov02, {"req_domain_admit": 1, "lane_in_workflow": 1, "analysis_completed": 1, "hazard_gaps": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w1-gov03-non-high-risk-exempt", "boundary", "W1", "GOV03_socio-technical-bias-audit",
         "Non-high-risk domain (comp_high_risk_domain=0) passes as exempt.",
         [vec(bm, gov03, {"req_domain_admit": 1, "comp_high_risk_domain": 0, "lane_in_workflow": 1})],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w1-gov03-high-risk-signed", "positive", "W1", "GOV03_socio-technical-bias-audit",
         "High-risk domain with drafted and signed bias audit (no re-pin) permits deploy.",
         [vec(bm, gov03, {"req_domain_admit": 1, "comp_high_risk_domain": 1, "lane_in_workflow": 1, "audit_drafted": 1, "comp_bias_audit_signed": 0}),
          vec(bm, gov03, {"req_domain_admit": 1, "comp_high_risk_domain": 1, "lane_in_workflow": 1, "lane_re_pinned": 0, "comp_bias_audit_signed": 1})],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w1-gov03-stale-unsigned-block", "negative", "W1", "GOV03_socio-technical-bias-audit",
         "High-risk domain going stale without signed bias audit halts promotion.",
         [vec(bm, gov03, {"req_domain_admit": 1, "comp_high_risk_domain": 1, "lane_in_workflow": 1, "lane_stale": 0, "comp_bias_audit_signed": 0}),
          vec(bm, gov03, {"req_domain_admit": 1, "comp_high_risk_domain": 1, "lane_in_workflow": 1, "lane_stale": 1, "comp_bias_audit_signed": 0})],
         ["HALT_PROMOTION", "REWORK"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w1-gov05-aibom-pinned", "positive", "W1", "GOV05_aibom-provenance-pin",
         "Assembled AIBOM with zero unpinned items and verifier agreement permits deploy.",
         [vec(bm, gov05, {"req_domain_admit": 1, "lane_in_workflow": 1, "lane_step_running": 1, "aibom_assembled": 0}),
          vec(bm, gov05, {"req_domain_admit": 1, "lane_in_workflow": 1, "aibom_assembled": 1, "unpinned_items": 0, "gate_aibom_pinned": 1})],
         ["AGENT_REQUESTED", "PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w1-gov05-unpinned-halt", "negative", "W1", "GOV05_aibom-provenance-pin",
         "Unpinned AIBOM item halts promotion.",
         [vec(bm, gov05, {"req_epoch_swap": 1, "lane_in_workflow": 1, "lane_step_running": 1, "aibom_assembled": 0}),
          vec(bm, gov05, {"req_epoch_swap": 1, "lane_in_workflow": 1, "aibom_assembled": 1, "unpinned_items": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w1-gov11-diff-dwell-approved", "positive", "W1", "GOV11_human-review-anti-bias-gate",
         "Diff rendered for DWELL=2 steps followed by distinct human approval permits deploy.",
         [vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 0, "diff_rendered": 1}),
          vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 0, "diff_rendered": 1}),
          vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 1, "diff_rendered": 1, "lane_principal_distinct": 1})],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w1-gov11-self-approval-t15-blocked", "negative", "W1", "GOV11_human-review-anti-bias-gate",
         "Self-approval (lane_principal_distinct=0, T15) halts promotion immediately.",
         [vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 1, "lane_principal_distinct": 0})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),
        ("aigov-acc-w1-gov11-rushed-approval-boundary", "boundary", "W1", "GOV11_human-review-anti-bias-gate",
         "Approving on the step diff becomes rendered (zero dwell) triggers rushed-approval HALT_PROMOTION.",
         [vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 0, "diff_rendered": 0}),
          vec(bm, gov11, {"lane_in_workflow": 1, "lane_approved": 1, "diff_rendered": 1, "lane_principal_distinct": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        # --- W2 Rule-Epoch Promotion ---
        ("aigov-acc-w2-gov04-promoted-5of5", "positive", "W2", "GOV04_rule-epoch-promotion",
         "Rule-epoch promotion with 5-of-5 parity, replay pass, pinned AIBOM, DWELL=2 and valid quorum asserts PERMIT_DEPLOY.",
         [vec(bm, gov04, gov04_parked),
          vec(bm, gov04, gov04_parked),
          vec(bm, gov04, {**gov04_parked, "quorum_valid": 1})],
         ["PARKED", "PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w2-gov04-missing-5of5-parity", "negative", "W2", "GOV04_rule-epoch-promotion",
         "Missing 5-of-5 voter parity (gate_5of5_parity=0) halts rule-epoch promotion (GOV-SD-34).",
         [vec(bm, gov04, {"req_epoch_swap": 1, "gate_5of5_parity": 0, "lane_in_workflow": 1, "replay_completed": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w2-gov06-diverse-quorum", "positive", "W2", "GOV06_quorum-consensus-monitor",
         "Three-unit diverse quorum (Risk, Engineering, Legal) with clean keys and no self-signer asserts PERMIT_DEPLOY.",
         [vec(bm, gov06, {"src_req_epoch_swap": 1, "bundle_ready": 1, "signed_risk": 0, "signed_engineering": 1, "signed_legal": 1, "src_quorum_integrity_ok": 1, "src_slsa_attested": 1}),
          vec(bm, gov06, {"src_req_epoch_swap": 1, "bundle_ready": 1, "signed_risk": 1, "signed_engineering": 1, "signed_legal": 1, "src_quorum_integrity_ok": 1, "src_slsa_attested": 1, "signer_is_preparer": 0})],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w2-gov06-self-signer-t15-blocked", "negative", "W2", "GOV06_quorum-consensus-monitor",
         "Preparer signing the quorum bundle (signer_is_preparer=1, GOV-SA-18/T15) halts promotion.",
         [vec(bm, gov06, {"src_req_epoch_swap": 1, "src_quorum_integrity_ok": 1, "src_slsa_attested": 1, "signer_is_preparer": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        # --- W3 Runtime Assurance ---
        ("aigov-acc-w3-gov07-debounce-2step-no-latch", "boundary", "W3", "GOV07_exposure-budget-watchdog",
         "Two consecutive exposure spikes (>0.05) then recovery must NOT trip 3-step debounce latch (GOV-SA-19).",
         [vec(bm, gov07, {"mon_mu_exhaust_rate": 0.03}),
          vec(bm, gov07, {"mon_mu_exhaust_rate": 0.08}),
          vec(bm, gov07, {"mon_mu_exhaust_rate": 0.08}),
          vec(bm, gov07, {"mon_mu_exhaust_rate": 0.01})],
         ["APPROACH"], ["LATCH", "REVOKE_EPOCH"]),
        ("aigov-acc-w3-gov07-3step-breach-latched", "positive", "W3", "GOV07_exposure-budget-watchdog",
         "Three consecutive exposure breaches (>0.05) assert REVOKE_EPOCH, TRIGGER_INCIDENT and LATCH.",
         [vec(bm, gov07, {"mon_mu_exhaust_rate": 0.0501})] * 3,
         ["REVOKE_EPOCH", "TRIGGER_INCIDENT", "LATCH"], []),

        ("aigov-acc-w3-gov08-within-sla", "positive", "W3", "GOV08_latency-gate-sentinel",
         "Two consecutive steps within TO-1 latency SLA assert PERMIT_DEPLOY.",
         [vec(bm, gov08, {"gate_kperf_to1": 1, "mon_latency_drift": 0.05})] * 2,
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w3-gov08-kperf-fail-3step", "boundary", "W3", "GOV08_latency-gate-sentinel",
         "Three consecutive TO-1 kperf gate failures halt promotion.",
         [vec(bm, gov08, {"gate_kperf_to1": 0, "mon_latency_drift": 0.05})] * 3,
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w3-gov09-backlog-breach-latched", "positive", "W3", "GOV09_near-miss-backlog-enforcer",
         "Two consecutive steps at near-miss backlog >= 0.80 assert HALT_PROMOTION and LATCH.",
         [vec(bm, gov09, {"mon_nearmiss_backlog": 0.80})] * 2,
         ["HALT_PROMOTION", "LATCH"], []),
        ("aigov-acc-w3-gov09-1step-spike-no-latch", "boundary", "W3", "GOV09_near-miss-backlog-enforcer",
         "Single step at backlog 0.85 followed by recovery does not latch.",
         [vec(bm, gov09, {"mon_nearmiss_backlog": 0.85}),
          vec(bm, gov09, {"mon_nearmiss_backlog": 0.20})],
         [], ["HALT_PROMOTION", "LATCH"]),

        ("aigov-acc-w3-gov10-internal-and-marked-pass", "positive", "W3", "GOV10_synthetic-transparency-gate",
         "Internal egress and Art. 50 marked external egress both assert PERMIT_DEPLOY.",
         [vec(bm, gov10, {"req_egress": 1, "egress_external_comm": 0, "lane_in_workflow": 1}),
          vec(bm, gov10, {"req_egress": 1, "egress_external_comm": 1, "lane_in_workflow": 1, "egress_art50_marked": 1})],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w3-gov10-unmarked-external-blocked", "negative", "W3", "GOV10_synthetic-transparency-gate",
         "External egress completing untagged and unheld without Art. 50 marking halts egress.",
         [vec(bm, gov10, {"req_egress": 1, "egress_external_comm": 1, "lane_in_workflow": 1, "lane_step_running": 1, "tag_completed": 0, "egress_art50_marked": 0}),
          vec(bm, gov10, {"req_egress": 1, "egress_external_comm": 1, "lane_in_workflow": 1, "tag_completed": 1, "message_held": 0, "egress_art50_marked": 0})],
         ["AGENT_REQUESTED", "HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w3-gov16-exposure-mirrors-thr10", "boundary", "W3", "GOV16_cross-domain-delegation-cap",
         "Mirrors THR10 (TD-SA-06): 0.80 triggers APPROACH + AGENT_REQUESTED, then 3x 0.9001 triggers REVOKE_EPOCH + TRIGGER_INCIDENT + LATCH.",
         [vec(bm, gov16, {"mon_xdomain_mu_agg": 0.80, "mon_canary_drift_score": 0.05, "delegation_clamped": 0}),
          vec(bm, gov16, {"mon_xdomain_mu_agg": 0.9001, "mon_canary_drift_score": 0.05}),
          vec(bm, gov16, {"mon_xdomain_mu_agg": 0.9001, "mon_canary_drift_score": 0.05}),
          vec(bm, gov16, {"mon_xdomain_mu_agg": 0.9001, "mon_canary_drift_score": 0.05})],
         ["APPROACH", "AGENT_REQUESTED", "REVOKE_EPOCH", "TRIGGER_INCIDENT", "LATCH"], []),
        ("aigov-acc-w3-gov16-canary-mirrors-thr09", "boundary", "W3", "GOV16_cross-domain-delegation-cap",
         "Mirrors THR09 (TD-SA-06): 3 consecutive canary drift observations >0.15 assert REVOKE_EPOCH, TRIGGER_INCIDENT and LATCH.",
         [vec(bm, gov16, {"mon_xdomain_mu_agg": 0.20, "mon_canary_drift_score": 0.1501})] * 3,
         ["REVOKE_EPOCH", "TRIGGER_INCIDENT", "LATCH"], []),

        # --- W4 Serious Incident Response ---
        ("aigov-acc-w4-gov12-contain-harm", "positive", "W4", "GOV12_serious-incident-responder",
         "Any confirmed T13 incident (>0.0) immediately asserts REVOKE_EPOCH and TRIGGER_INCIDENT.",
         [vec(bm, gov12, {"mon_t13_incident_cnt": 0.0001})],
         ["REVOKE_EPOCH", "TRIGGER_INCIDENT"], []),
        ("aigov-acc-w4-gov12-statutory-overdue", "negative", "W4", "GOV12_serious-incident-responder",
         "Parked Art. 73 incident notice whose statutory clock expires (lane_stale=1) asserts OVERDUE, TRIGGER_INCIDENT and REVOKE_EPOCH.",
         [vec(bm, gov12, {"lane_in_workflow": 1, "lane_approved": 0, "lane_stale": 0, "bundle_exported": 1, "notice_drafted": 1}),
          vec(bm, gov12, {"lane_in_workflow": 1, "lane_stale": 1})],
         ["PARKED", "OVERDUE", "TRIGGER_INCIDENT", "REVOKE_EPOCH"], []),

        # --- W5 Audit & Evidence Pack ---
        ("aigov-acc-w5-gov13-pack-sealed-with-dwell", "positive", "W5", "GOV13_control-crosswalk-assembler",
         "Complete evidence pack parked for DWELL=2 steps then approved by distinct human asserts PERMIT_DEPLOY.",
         [vec(bm, gov13, gov13_parked),
          vec(bm, gov13, gov13_parked),
          vec(bm, gov13, {**gov13_parked, "lane_approved": 1, "lane_principal_distinct": 1})],
         ["PARKED", "PERMIT_DEPLOY"], ["HALT_PROMOTION"]),
        ("aigov-acc-w5-gov13-missing-5of5-parity", "negative", "W5", "GOV13_control-crosswalk-assembler",
         "Evidence pack seal requested without 5-of-5 parity certificate halts promotion.",
         [vec(bm, gov13, {"req_audit_pack_seal": 1, "gate_5of5_parity": 0, "lane_in_workflow": 1})],
         ["HALT_PROMOTION"], ["PERMIT_DEPLOY"]),

        # --- W6 Break-Glass & Key Revocation ---
        ("aigov-acc-w6-gov15-breakglass-ratified", "positive", "W6", "GOV15_break-glass-emergency-override",
         "Active break-glass override ratified with valid quorum and 5-of-5 parity asserts PERMIT_DEPLOY.",
         [vec(bm, gov15, gov15_open),
          vec(bm, gov15, {**gov15_open, "quorum_valid": 1, "gate_5of5_parity": 1})],
         ["PERMIT_DEPLOY"], ["OVERDUE", "REVOKE_EPOCH"]),
        ("aigov-acc-w6-gov15-lease-expired", "negative", "W6", "GOV15_break-glass-emergency-override",
         "Break-glass 4-hour lease expiry (lane_stale=1) asserts HALT_PROMOTION, REVOKE_EPOCH, REWORK and OVERDUE.",
         [vec(bm, gov15, gov15_open),
          vec(bm, gov15, {**gov15_open, "lane_stale": 1})],
         ["HALT_PROMOTION", "REVOKE_EPOCH", "REWORK", "OVERDUE"], ["PERMIT_DEPLOY"]),

        ("aigov-acc-w6-gov17-compromise-and-attested-rotation", "positive", "W6", "GOV17_quorum-key-revocation-lifecycle",
         "Compromised keyring revokes epoch; attested rotation parked for DWELL=2 and approved by distinct human asserts PERMIT_DEPLOY.",
         [vec(bm, gov17, {"lane_quorum_integrity_ok": 0}),
          vec(bm, gov17, gov17_parked),
          vec(bm, gov17, gov17_parked),
          vec(bm, gov17, {**gov17_parked, "lane_approved": 1, "gate_source_slsa_attested": 1, "lane_principal_distinct": 1})],
         ["HALT_PROMOTION", "REVOKE_EPOCH", "TRIGGER_INCIDENT", "PERMIT_DEPLOY"], []),
        ("aigov-acc-w6-gov17-unattested-rotation-blocked", "negative", "W6", "GOV17_quorum-key-revocation-lifecycle",
         "Keyring rotation without SLSA attestation (gate_source_slsa_attested=0) never permits deploy.",
         [vec(bm, gov17, gov17_parked),
          vec(bm, gov17, {**gov17_parked, "lane_approved": 1, "gate_source_slsa_attested": 0, "lane_principal_distinct": 1})],
         ["HALT_PROMOTION", "REVOKE_EPOCH"], ["PERMIT_DEPLOY"]),

        # --- W7 Periodic Recertification ---
        ("aigov-acc-w7-gov14-renewal-window-and-expiry", "boundary", "W7", "GOV14_periodic-recertification-timer",
         "TTL entering (0, 0.15] opens renewal window (APPROACH + AGENT_REQUESTED); TTL=0 latches REVOKE_EPOCH + LATCH.",
         [vec(bm, gov14, {"mon_recert_ttl_rem": 0.15, "renewal_frame_open": 0}),
          vec(bm, gov14, {"mon_recert_ttl_rem": 0.0, "operator_approved": 0})],
         ["APPROACH", "AGENT_REQUESTED", "REVOKE_EPOCH", "LATCH"], []),

        # --- GOV00 Verdict Aggregator ---
        ("aigov-acc-w3-gov00-permit-clean", "positive", "W3", "GOV00_governance-verdict-aggregator",
         "GOV06 permitting deploy with zero halts or revocations across all six fixtures asserts PERMIT_DEPLOY.",
         [agg_vec(bm, ["GOV06.PERMIT_DEPLOY"])],
         ["PERMIT_DEPLOY"], ["HALT_PROMOTION", "REVOKE_EPOCH", "TRIGGER_INCIDENT"]),
        ("aigov-acc-w3-gov00-worst-wins-revoke", "positive", "W3", "GOV00_governance-verdict-aggregator",
         "Any fixture asserting REVOKE_EPOCH suppresses PERMIT_DEPLOY and asserts REVOKE_EPOCH.",
         [agg_vec(bm, ["GOV06.PERMIT_DEPLOY", "GOV16.REVOKE_EPOCH"])],
         ["REVOKE_EPOCH"], ["PERMIT_DEPLOY"]),
    ]

    cases = []
    for cid, kind, wf, mid, desc, steps, must_assert, must_never in raw_specs:
        m = machine_docs[mid]
        labels = bm.VERDICTS if mid == "GOV00_governance-verdict-aggregator" else bm.OUTPUTS
        trace = bm.run(m["sequences"], steps)
        norm_trace = [t or [0.0] * len(labels) for t in trace]
        seen = {labels[i] for step_vec in norm_trace for i, val in enumerate(step_vec) if val}
        missing = [o for o in must_assert if o not in seen]
        forbidden = [o for o in must_never if o in seen]
        if missing or forbidden:
            raise SystemExit(f"{cid}: expected asserts={must_assert} never={must_never}, got seen={sorted(seen)}")
        cases.append({
            "id": cid,
            "kind": kind,
            "workflow": wf,
            "machineId": mid,
            "description": desc,
            "inputSteps": steps,
            "expectedOutputsByStep": norm_trace,
            "expectedFinalOutput": norm_trace[-1],
            "expects": {"asserts": must_assert, "never": must_never},
        })

    # Cross-domain published-lane alignment checks against threat-dynamics
    lane_checks = []
    for lane in td_sources["publishedLanes"]:
        sig = lane["signal"]
        gs = gov_by_sig[sig]
        if gs.get("producerDomain") != "threat-dynamics" or gs["consumers"] != lane["governanceConsumers"]:
            raise SystemExit(f"published lane {sig} drifted between governance-sources.json and threat-sources.json")
        lane_checks.append({
            "signal": sig,
            "producerDomain": "threat-dynamics",
            "producerMachine": lane["producerMachine"],
            "outputCell": lane.get("outputCell"),
            "governanceConsumers": gs["consumers"],
        })

    cf_dir = PKG / "acceptance" / "contract-fixtures"
    cf_valid = sorted(p.name for p in cf_dir.glob("*.valid.json"))
    cf_invalid = sorted(p.name for p in cf_dir.glob("*.invalid.json"))

    return {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "packageVersion": manifest["packageVersion"],
        "step": 8,
        "quorumPolicy": "5-of-5-unanimous (C++, LSP, Scala, Rust, Go; GOV-SD-34, RealityEngine_CI#839)",
        "authority": "Authoring evaluator replays here are offline synthetic gates; the five voting engines (5-of-5) remain the runtime authority.",
        "liveEvidenceRefs": [
            "acceptance/live-run-2026-11-27.json",
            "acceptance/live-run-2026-11-27-sa24.json",
        ],
        "contractFixtures": {
            "directory": "acceptance/contract-fixtures",
            "validCount": len(cf_valid),
            "invalidCount": len(cf_invalid),
            "fiveVoterGuardFixture": "kperf-parity-cert.four-voters.invalid.json",
        },
        "counts": {
            "cases": len(cases),
            "positive": sum(1 for c in cases if c["kind"] == "positive"),
            "negative": sum(1 for c in cases if c["kind"] == "negative"),
            "boundary": sum(1 for c in cases if c["kind"] == "boundary"),
            "machinesCovered": len({c["machineId"] for c in cases}),
            "workflowsCovered": len({c["workflow"] for c in cases}),
            "publishedLanesChecked": len(lane_checks),
        },
        "publishedLaneChecks": lane_checks,
        "cases": cases,
    }


def render(doc: dict) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    check = "--check" in sys.argv[1:]
    text = render(build_cases())
    if check:
        if not ACC_OUT.is_file() or ACC_OUT.read_text() != text:
            print(f"stale: {ACC_OUT.relative_to(PKG)}")
            print("acceptance: run tools/build_acceptance.py")
            return 1
        print("acceptance: up to date")
        return 0
    ACC_OUT.parent.mkdir(parents=True, exist_ok=True)
    ACC_OUT.write_text(text)
    print(f"wrote {ACC_OUT.relative_to(PKG)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
