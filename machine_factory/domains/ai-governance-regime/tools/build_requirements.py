#!/usr/bin/env python3
"""Build Step 3 framework requirements, crosswalk and Source producer staging.

    python3 tools/build_requirements.py            # write source-requirements.json and source-reference-map.json
    python3 tools/build_requirements.py --check    # fail if written files differ from a fresh build

Follows the ifrs-accounting Step 3 pattern (GOV-SD-03, GOV-SD-14, GOV-SD-16):
  * source-requirements.json:
      - pinned framework editions in scope for v1, plus explicit out-of-scope
        declarations for deferred frameworks (never claimed as aligned);
      - control-by-control obligations, required evidence asset types, enforcing
        machines, workflows and GOV-R28 crosswalk corrections;
      - milestone-scoped producer staging for every input signal (37) and
        completion Source (16) in governance-sources.json.
  * source-reference-map.json:
      - per-machine map across all 18 machines (GOV00..GOV17) to pinned control
        IDs, frameworks, workflows and evidence asset types.

External licensed standard text (ISO/IEC 42001/42005) is never copied into git;
editions are pinned by canonical publication identifier and control structure,
and external third-party certification (ISO/IEC 42006) stays outside engine scope.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
REQ_OUT = PKG / "source-requirements.json"
MAP_OUT = PKG / "source-reference-map.json"

FRAMEWORKS = [
    {
        "id": "ISO-IEC-42001",
        "title": "ISO/IEC 42001:2023 — Information technology — Artificial intelligence — Management system (AIMS)",
        "edition": "ISO/IEC 42001:2023 (First edition, 2023-12)",
        "status": "in-scope-v1",
        "textPolicy": "licensed-external-not-copied",
        "scopeNote": "Annex A controls (A.2..A.10) and Clauses 9.1 / 10.2 mapped as evidence obligations; formal Stage 2 certification is granted only by an accredited body under ISO/IEC 42006.",
    },
    {
        "id": "ISO-IEC-42005",
        "title": "ISO/IEC 42005:2025 — Information technology — Artificial intelligence — AI system impact assessment",
        "edition": "ISO/IEC 42005:2025 (First edition, 2025-05)",
        "status": "in-scope-v1",
        "textPolicy": "licensed-external-not-copied",
        "scopeNote": "Impact assessment lifecycle obligations enforced through GOV01 and IMPACT-ASSESSMENT.",
    },
    {
        "id": "EU-AI-ACT",
        "title": "Regulation (EU) 2024/1689 (EU Artificial Intelligence Act)",
        "edition": "OJ L, 2024/1689, 2024-07-12",
        "status": "in-scope-v1",
        "textPolicy": "public-statute-pinned-by-article",
        "scopeNote": "High-risk and transparency obligations (Arts. 9, 10, 11, 12, 13, 14, 15, 17, 26(2), 26(6), 27, 50, 53, 72, 73, Annex IV); conformity assessment and regulatory filing remain external human acts.",
    },
    {
        "id": "NIST-AI-RMF",
        "title": "NIST AI Risk Management Framework (AI RMF 1.0) and Generative AI Profile (NIST AI 600-1)",
        "edition": "NIST AI 100-1 (2023-01) & NIST AI 600-1 (2024-07)",
        "status": "in-scope-v1",
        "textPolicy": "public-standard-pinned-by-function",
        "scopeNote": "Govern, Map, Measure and Manage functions aligned to W1-W7 workflows and runtime watchdogs.",
    },
    {
        "id": "OWASP-AGENTIC",
        "title": "OWASP Top 10 for Agentic Applications (2026) and OWASP Agent Control Standard (ACS)",
        "edition": "OWASP Agentic Top 10 (2026) & OWASP ACS v0.1.5 (re-a2a-v0.1)",
        "status": "in-scope-v1",
        "textPolicy": "public-standard-pinned-by-id",
        "scopeNote": "ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 and ACS v0.1.5 hooks/signing/audit (RealityEngine_CI docs/A2A_FRAMEWORK_SPEC.md, docs/ACS_CONFORMANCE_CLAIM.md).",
    },
    {
        "id": "MITRE-ATLAS",
        "title": "MITRE ATLAS (Adversarial Threat Landscape for Artificial-Intelligence Systems)",
        "edition": "MITRE ATLAS 2026 release (AML.T0080, AML.T0082, AML.T0098, AML.T0101)",
        "status": "in-scope-v1",
        "textPolicy": "public-matrix-pinned-by-technique",
        "scopeNote": "Detection and classification live in peer domain threat-dynamics (GOV-SD-10/11); this domain consumes published gates and enforces containment.",
    },
    {
        "id": "RE-BASELINE",
        "title": "RealityEngine: Deterministic Pre-Execution Governance for Agentic AI with Temporally Bounded Incompleteness",
        "edition": "V0.19, v0.0.3 progress revision (2026-11-25, provisional per GOV-SD-18)",
        "status": "in-scope-v1",
        "textPolicy": "pinned-in-package",
        "localPath": "intake/BASELINE-V0.19-NIST.md",
        "sha256": "5c60c2cf184d8a94c9c11b1a7a03943a6ca95073e40f4495f655551b7c56b0bd",
        "scopeNote": "Authoritative internal baseline for T1-T22, TO-1-TO-18, Proposition 1, S1-S6 and 5-of-5 quorum (amended by CI#839).",
    },
    {
        "id": "ISO-IEC-42006",
        "title": "ISO/IEC 42006:2025 — Requirements for bodies providing audit and certification of AI management systems",
        "edition": "ISO/IEC 42006:2025",
        "status": "out-of-scope-v1",
        "textPolicy": "not-applicable-to-operator",
        "scopeNote": "Governs external accredited certification bodies, not the operator's system. The domain produces evidence packs for an ISO/IEC 42006 auditor; it does not claim ISO/IEC 42006 conformity.",
    },
    {
        "id": "CSA-AICM",
        "title": "Cloud Security Alliance AI Controls Matrix (AICM)",
        "edition": "deferred",
        "status": "out-of-scope-v1",
        "textPolicy": "deferred-post-v1",
        "scopeNote": "Out of scope for v1 (GOV-SD-14); not claimed as aligned.",
    },
    {
        "id": "CO-AI-ACT",
        "title": "Colorado Artificial Intelligence Act (SB 24-205)",
        "edition": "deferred",
        "status": "out-of-scope-v1",
        "textPolicy": "deferred-post-v1",
        "scopeNote": "Jurisdictional state statute deferred beyond v1 (GOV-SD-14); not claimed as aligned.",
    },
    {
        "id": "TX-TRAIGA",
        "title": "Texas Responsible Artificial Intelligence Governance Act (TRAIGA)",
        "edition": "deferred",
        "status": "out-of-scope-v1",
        "textPolicy": "deferred-post-v1",
        "scopeNote": "Jurisdictional state statute deferred beyond v1 (GOV-SD-14); not claimed as aligned.",
    },
    {
        "id": "CN-AISGF-3",
        "title": "China AI Safety Governance Framework 3.0",
        "edition": "deferred",
        "status": "out-of-scope-v1",
        "textPolicy": "deferred-post-v1",
        "scopeNote": "Out of scope for v1 (GOV-SD-14); not claimed as aligned.",
    },
    {
        "id": "MULTILATERAL-PRINCIPLES",
        "title": "OECD AI Principles, UNESCO Recommendation on AI Ethics, IEEE 7000, UN Global Dialogue",
        "edition": "design-input-only",
        "status": "out-of-scope-v1",
        "textPolicy": "design-input-non-certifiable",
        "scopeNote": "High-level principles informing organizational design; not certifiable control sets and out of v1 control scope (GOV-SD-14).",
    },
]

# Authoritative v1 controls (re-derived per GOV-R28; fixes GOV-R22 crosswalk misfilings).
CONTROLS = [
    {
        "id": "GOV-CTL-01",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.2.2-A.2.4",
        "title": "AI Policy Development, Alignment and Periodic Review",
        "obligation": "Codify enforceable domain policy as versioned machine manifests and require periodic recertification before lease expiry.",
        "requiredEvidence": ["TASK-SUFFICIENCY-DOSSIER", "QUORUM-LEDGER", "STATEMENT-OF-APPLICABILITY"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV06_quorum-consensus-monitor", "GOV14_periodic-recertification-timer"],
        "workflows": ["W1", "W2", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-02",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.3.2-A.3.3",
        "title": "Internal Organization: AI Roles, Separation of Duties and Concern Reporting",
        "obligation": "Enforce distinct human approval roles (approver != preparer, agents excluded per T15), diverse organizational quorum signers (Risk, Engineering, Legal), and structured escalation of safety concerns.",
        "requiredEvidence": ["QUORUM-LEDGER", "QUORUM-KEYRING", "TASK-SUFFICIENCY-DOSSIER", "INCIDENT-ARCHIVE"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV06_quorum-consensus-monitor", "GOV11_human-review-anti-bias-gate", "GOV12_serious-incident-responder", "GOV15_break-glass-emergency-override", "GOV17_quorum-key-revocation-lifecycle"],
        "workflows": ["W1", "W2", "W5", "W6"],
        "milestone": "v1",
        "crosswalkCorrection": "GOV-R28 / GOV-R22: separation of duties and governance roles filed under ISO/IEC 42001 A.3.2-A.3.3 (not A.6).",
    },
    {
        "id": "GOV-CTL-03",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.4.2-A.4.6",
        "title": "Resources for AI Systems: Model, Data, Tooling and Runtime Provenance",
        "obligation": "Pin cryptographic SHA-256 digests for foundation models, quantizations, optional residual taps/SAE dictionaries, and all five voting runtime binaries plus conformance followers.",
        "requiredEvidence": ["AIBOM", "PARITY-CERTIFICATE"],
        "enforcingMachines": ["GOV05_aibom-provenance-pin"],
        "workflows": ["W1", "W2", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-04",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.5.2-A.5.5",
        "title": "Assessing Impacts of AI Systems",
        "obligation": "Complete and independently approve an ISO/IEC 42005 impact assessment and hazard-sufficiency dossier before domain admission or renewal.",
        "requiredEvidence": ["IMPACT-ASSESSMENT", "TASK-SUFFICIENCY-ANALYSIS", "TASK-SUFFICIENCY-DOSSIER"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV02_task-sufficiency-gate"],
        "workflows": ["W1", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-05",
        "frameworkId": "ISO-IEC-42005",
        "reference": "ISO-42005:2025 Cl. 5-7",
        "title": "AI System Impact Assessment Lifecycle and Re-Assessment",
        "obligation": "Identify foreseeable individual and societal impacts, record explicit unresolved sections without guessing, and trigger re-assessment on material rule-epoch or annual renewal changes.",
        "requiredEvidence": ["IMPACT-ASSESSMENT", "TASK-SUFFICIENCY-DOSSIER"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV14_periodic-recertification-timer"],
        "workflows": ["W1", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-06",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.6.1.2-A.6.1.3",
        "title": "AI System Life Cycle: Responsible Design, Replay and Change Promotion",
        "obligation": "Gate every rule-epoch promotion on sandbox K-line near-miss replay, 5-of-5 voter parity, proven-rule-set memorialization (GOV-SD-32), and human approval quorum dwell.",
        "requiredEvidence": ["CANDIDATE-RULE-SET", "REPLAY-REPORT", "PARITY-CERTIFICATE", "PROVEN-RULE-SET", "QUORUM-LEDGER"],
        "enforcingMachines": ["GOV04_rule-epoch-promotion", "GOV06_quorum-consensus-monitor"],
        "workflows": ["W2"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-07",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.6.2.2-A.6.2.5",
        "title": "System Requirements, Verification, Validation and Controlled Deployment",
        "obligation": "Verify declared hazard sets, fail-safe vectors, 5-of-5 cross-runtime equivalence, and timing gates before promoting or deploying a corpus epoch; provide bounded emergency break-glass with mandatory post-hoc ratification.",
        "requiredEvidence": ["TASK-SUFFICIENCY-ANALYSIS", "PARITY-CERTIFICATE", "QUORUM-LEDGER", "EMERGENCY-EPOCH-RECORD"],
        "enforcingMachines": ["GOV02_task-sufficiency-gate", "GOV04_rule-epoch-promotion", "GOV08_latency-gate-sentinel", "GOV15_break-glass-emergency-override", "GOV00_governance-verdict-aggregator"],
        "workflows": ["W1", "W2", "W3", "W6"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-08",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.6.2.6",
        "title": "Human Oversight and Anti-Automation-Bias Operation",
        "obligation": "Require deterministic canonical diff rendering and minimum dwell before human approval; reject blind approvals, stale heads, and re-pinned revisions (T16).",
        "requiredEvidence": ["CONTINUATION-RECEIPT-LEDGER", "QUORUM-LEDGER"],
        "enforcingMachines": ["GOV11_human-review-anti-bias-gate", "GOV01_impact-dossier-lifecycle", "GOV04_rule-epoch-promotion", "GOV13_control-crosswalk-assembler"],
        "workflows": ["W1", "W2", "W4", "W5", "W6"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-09",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.6.2.7-A.6.2.8",
        "title": "Technical Documentation and Automated Tamper-Evident Event Logging",
        "obligation": "Maintain RFC 8785 canonicalized, Ed25519-signed, hash-chained lifecycle continuation receipts and sealed epoch evidence packs; stage engine-side write-ahead logging (GOV-R26).",
        "requiredEvidence": ["CONTINUATION-RECEIPT-LEDGER", "INCIDENT-ARCHIVE", "AUDITOR-EVIDENCE-PACK", "STATEMENT-OF-APPLICABILITY"],
        "enforcingMachines": ["GOV12_serious-incident-responder", "GOV13_control-crosswalk-assembler"],
        "workflows": ["W5"],
        "milestone": "v1",
        "crosswalkCorrection": "GOV-R28 / GOV-R22: event logging pinned specifically to A.6.2.8 and technical documentation to A.6.2.7.",
    },
    {
        "id": "GOV-CTL-10",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.7.2-A.7.5",
        "title": "Data for AI Systems: Lineage, Quality and Bias Auditing",
        "obligation": "Require signed data-lineage and socio-technical bias audits for high-risk domains and pin training/evaluation data digests in the AIBOM.",
        "requiredEvidence": ["BIAS-AUDIT", "AIBOM"],
        "enforcingMachines": ["GOV03_socio-technical-bias-audit", "GOV05_aibom-provenance-pin"],
        "workflows": ["W1"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-11",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.8.2-A.8.5",
        "title": "Information for Interested Parties: Transparency and Incident Reporting",
        "obligation": "Gate external AI-generated communications on machine-readable provenance marking, log outbound egress decisions, and prepare timely incident notices.",
        "requiredEvidence": ["EGRESS-PROVENANCE-LOG", "SERIOUS-INCIDENT-NOTICE"],
        "enforcingMachines": ["GOV10_synthetic-transparency-gate", "GOV12_serious-incident-responder"],
        "workflows": ["W4", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-12",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.9.2-A.9.4",
        "title": "Use of AI Systems: Intended Use, Runtime Oversight and Operational Monitoring",
        "obligation": "Continuously monitor conserved exposure budgets, latency drift, near-miss backlogs, and cross-domain delegation caps; latch containment on sustained breaches until operator-approved recovery.",
        "requiredEvidence": ["INCIDENT-TRIAGE-SUMMARY", "NEAR-MISS-CLASSIFICATION", "INCIDENT-ARCHIVE"],
        "enforcingMachines": ["GOV00_governance-verdict-aggregator", "GOV07_exposure-budget-watchdog", "GOV08_latency-gate-sentinel", "GOV09_near-miss-backlog-enforcer", "GOV16_cross-domain-delegation-cap"],
        "workflows": ["W3"],
        "milestone": "v1",
        "crosswalkCorrection": "GOV-R28 / GOV-R22: operational use and runtime oversight filed under ISO/IEC 42001 A.9.2-A.9.4 (not A.6).",
    },
    {
        "id": "GOV-CTL-13",
        "frameworkId": "ISO-IEC-42001",
        "reference": "A.10.2-A.10.3",
        "title": "Third-Party and Supplier Relationships",
        "obligation": "Pin upstream foundation model artifacts, verify cross-boundary Source provenance and TLS 1.3/mTLS trust boundaries, and monitor vendor drift via threat-dynamics.",
        "requiredEvidence": ["AIBOM", "QUORUM-KEYRING"],
        "enforcingMachines": ["GOV05_aibom-provenance-pin", "GOV16_cross-domain-delegation-cap", "GOV17_quorum-key-revocation-lifecycle"],
        "workflows": ["W1", "W2", "W3", "W6"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-14",
        "frameworkId": "ISO-IEC-42001",
        "reference": "Clause 9.1 & Clause 10.2",
        "title": "Monitoring, Measurement, Evaluation and Nonconformity Corrective Action",
        "obligation": "Measure runtime parity and compliance receipts continuously, seal audit evidence packs per release/epoch, and drive corrective action frames on incidents or expired certifications.",
        "requiredEvidence": ["CONTINUATION-RECEIPT-LEDGER", "INCIDENT-ARCHIVE", "AUDITOR-EVIDENCE-PACK", "STATEMENT-OF-APPLICABILITY"],
        "enforcingMachines": ["GOV12_serious-incident-responder", "GOV13_control-crosswalk-assembler", "GOV14_periodic-recertification-timer"],
        "workflows": ["W5", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-15",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 9 & Art. 27",
        "title": "Risk Management System and Fundamental Rights Impact Assessment (FRIA)",
        "obligation": "Maintain a documented risk-management dossier with declared hazards and complete a signed Art. 27 FRIA before admitting or renewing high-risk domains.",
        "requiredEvidence": ["TASK-SUFFICIENCY-ANALYSIS", "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT", "TASK-SUFFICIENCY-DOSSIER"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV02_task-sufficiency-gate"],
        "workflows": ["W1", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-16",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 10, Art. 11, Art. 53 & Annex IV",
        "title": "Data Governance, Technical Documentation and GPAI Model Provenance",
        "obligation": "Audit data lineage and bias for high-risk domains and pin foundation model digests, quantization builds, and documentation artifacts in the AIBOM.",
        "requiredEvidence": ["BIAS-AUDIT", "AIBOM"],
        "enforcingMachines": ["GOV03_socio-technical-bias-audit", "GOV05_aibom-provenance-pin"],
        "workflows": ["W1", "W2"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-17",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 12, Art. 14, Art. 26(2) & Art. 26(6)",
        "title": "Record-Keeping, Human Oversight and Deployer Log Retention",
        "obligation": "Generate tamper-evident automatic logs of approval continuations and runtime decisions, and enforce effective human oversight with diff inspection and stop/revoke authority.",
        "requiredEvidence": ["CONTINUATION-RECEIPT-LEDGER", "QUORUM-LEDGER", "AUDITOR-EVIDENCE-PACK"],
        "enforcingMachines": ["GOV11_human-review-anti-bias-gate", "GOV13_control-crosswalk-assembler", "GOV00_governance-verdict-aggregator"],
        "workflows": ["W1", "W2", "W4", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-18",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 15(1)-(4) & Art. 17",
        "title": "Accuracy, Robustness, Cybersecurity and Quality Management System",
        "obligation": "Prove deterministic 5-of-5 engine equivalence, guard against runtime latency/exposure/delegation faults, enforce adversarial red-team gating via threat-dynamics, and govern changes via an approval quorum.",
        "requiredEvidence": ["PARITY-CERTIFICATE", "QUORUM-LEDGER", "PROVEN-RULE-SET", "EMERGENCY-EPOCH-RECORD", "QUORUM-KEYRING"],
        "enforcingMachines": ["GOV04_rule-epoch-promotion", "GOV06_quorum-consensus-monitor", "GOV08_latency-gate-sentinel", "GOV15_break-glass-emergency-override", "GOV16_cross-domain-delegation-cap", "GOV17_quorum-key-revocation-lifecycle"],
        "workflows": ["W2", "W3", "W6"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-19",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 13 & Art. 50",
        "title": "Transparency and Machine-Readable Marking of AI-Generated Outputs",
        "obligation": "Inspect outbound external communications at the A2A/MCP boundary, require machine-readable AI provenance marking before release, and append signed egress records.",
        "requiredEvidence": ["EGRESS-PROVENANCE-LOG"],
        "enforcingMachines": ["GOV10_synthetic-transparency-gate"],
        "workflows": ["W4", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-20",
        "frameworkId": "EU-AI-ACT",
        "reference": "Art. 72 & Art. 73",
        "title": "Post-Market Monitoring and Serious Incident Reporting",
        "obligation": "Archive incident K-line bundles, draft serious-incident notices with explicit statutory deadline basis (never hardcoded in schema, GOV-SD-29 rule 8), and track overdue escalation.",
        "requiredEvidence": ["INCIDENT-ARCHIVE", "SERIOUS-INCIDENT-NOTICE", "INCIDENT-TRIAGE-SUMMARY"],
        "enforcingMachines": ["GOV07_exposure-budget-watchdog", "GOV12_serious-incident-responder", "GOV16_cross-domain-delegation-cap"],
        "workflows": ["W3", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-21",
        "frameworkId": "NIST-AI-RMF",
        "reference": "GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1",
        "title": "Lifecycle AI Risk Governance, Mapping, Measurement and Management",
        "obligation": "Map declared domain hazards and AIBOM supply chains (MAP), measure continuous exposure/latency/near-miss/canary signals (MEASURE), govern policies and accountability (GOVERN), and contain/recover breaches (MANAGE).",
        "requiredEvidence": ["TASK-SUFFICIENCY-DOSSIER", "AIBOM", "PARITY-CERTIFICATE", "INCIDENT-TRIAGE-SUMMARY", "NEAR-MISS-CLASSIFICATION", "AUDITOR-EVIDENCE-PACK"],
        "enforcingMachines": ["GOV00_governance-verdict-aggregator", "GOV01_impact-dossier-lifecycle", "GOV02_task-sufficiency-gate", "GOV04_rule-epoch-promotion", "GOV05_aibom-provenance-pin", "GOV07_exposure-budget-watchdog", "GOV08_latency-gate-sentinel", "GOV09_near-miss-backlog-enforcer", "GOV13_control-crosswalk-assembler", "GOV14_periodic-recertification-timer", "GOV16_cross-domain-delegation-cap"],
        "workflows": ["W1", "W2", "W3", "W5", "W7"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-22",
        "frameworkId": "OWASP-AGENTIC",
        "reference": "ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5",
        "title": "Agentic AI Governance, Anti-Automation-Bias and A2A Boundary Enforcement",
        "obligation": "Enforce task-scoped EdDSA capabilities (T15), canonical diff dwell against trust exploitation (ASI09), A2A/MCP egress tagging, cross-domain delegation caps (ASI07/08/10), and fail-closed ACS v0.1.5 governance.",
        "requiredEvidence": ["EGRESS-PROVENANCE-LOG", "CONTINUATION-RECEIPT-LEDGER", "INCIDENT-TRIAGE-SUMMARY", "QUORUM-LEDGER"],
        "enforcingMachines": ["GOV06_quorum-consensus-monitor", "GOV10_synthetic-transparency-gate", "GOV11_human-review-anti-bias-gate", "GOV16_cross-domain-delegation-cap"],
        "workflows": ["W2", "W3", "W4", "W6"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-23",
        "frameworkId": "MITRE-ATLAS",
        "reference": "AML.T0080, AML.T0082, AML.T0098, AML.T0101",
        "title": "Adversarial Threat Gate Consumption and Containment",
        "obligation": "Consume published adversarial red-team, canary-drift and cross-domain exposure gates from peer domain threat-dynamics (GOV-SD-10/11) and enforce admission/containment verdicts.",
        "requiredEvidence": ["TASK-SUFFICIENCY-DOSSIER", "INCIDENT-TRIAGE-SUMMARY", "INCIDENT-ARCHIVE"],
        "enforcingMachines": ["GOV01_impact-dossier-lifecycle", "GOV12_serious-incident-responder", "GOV16_cross-domain-delegation-cap"],
        "workflows": ["W1", "W3", "W5"],
        "milestone": "v1",
    },
    {
        "id": "GOV-CTL-24",
        "frameworkId": "RE-BASELINE",
        "reference": "V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839)",
        "title": "Temporally Bounded Incompleteness, Proven Rule Sets and Fail-Closed Hardening",
        "obligation": "Enforce Proposition 1 task-sufficiency analysis, zero-exposure meta-governance, proven-only rule memorialization (GOV-SD-32), 5-of-5 voter parity, bounded break-glass leases, and keyring revocation.",
        "requiredEvidence": ["TASK-SUFFICIENCY-ANALYSIS", "PROVEN-RULE-SET", "PARITY-CERTIFICATE", "EMERGENCY-EPOCH-RECORD", "QUORUM-KEYRING", "AUDITOR-EVIDENCE-PACK"],
        "enforcingMachines": ["GOV00_governance-verdict-aggregator", "GOV02_task-sufficiency-gate", "GOV04_rule-epoch-promotion", "GOV05_aibom-provenance-pin", "GOV06_quorum-consensus-monitor", "GOV07_exposure-budget-watchdog", "GOV09_near-miss-backlog-enforcer", "GOV13_control-crosswalk-assembler", "GOV15_break-glass-emergency-override", "GOV17_quorum-key-revocation-lifecycle"],
        "workflows": ["W1", "W2", "W3", "W5", "W6"],
        "milestone": "v1",
    },
]

# Per-signal milestone producer staging (GOV-SD-14, GOV-SD-16, GOV-R20).
# M0-existing: already produced by current suite services
# M1-admission-v1: required real producer for approve-domain.sh DOMAIN_INTEGRATION_RUNNER
# M2-hardening-post-admission: hardware/SLSA/engine-WAL/kperf/exposure-budget Design producers;
#   simulated Sources remain explicit until built (GOV-SD-16).
SIGNAL_STAGING = {
    "lane_in_workflow": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 2 already implemented."),
    "lane_re_pinned": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 3 already implemented (T16)."),
    "lane_approved": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 4 already implemented."),
    "lane_rework": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 5 already implemented."),
    "lane_step_running": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 6 already implemented."),
    "lane_stale": ("localAssetStorageStack", "M0-existing", "GOV-R19", "Lifecycle frame lane 7 already implemented."),
    "lane_principal_distinct": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19,GOV-R27", "Expose lifecycle T15 approver!=preparer & non-agent check as frame fact."),
    "lane_diff_rendered": ("RealityEngine_Manager", "M1-admission-v1", "GOV-R19,GOV-R20", "GOV11 deterministic diff renderer completion written into frame facts."),
    "quorum_valid": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19,GOV-R20", "Carry GOV06 approval-quorum verdict as frame fact into W2/W6 clones."),
    "gate_5of5_parity": ("RealityEngine_CI", "M1-admission-v1", "GOV-R20", "Emit Source from 5-of-5 regression-status.json / CES parity report (CI#839, #1033)."),
    "gate_aibom_pinned": ("localAssetStorageStack", "M1-admission-v1", "GOV-R20", "Verify frame AIBOM document against aibom-manifest.schema.json with zero unpinned items."),
    "comp_iso42005_signed": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19", "Derive from approved IMPACT-ASSESSMENT revision in W1 frame."),
    "comp_eu_fria_signed": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19", "Derive from approved FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT revision in W1 frame."),
    "comp_bias_audit_signed": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19", "Derive from approved BIAS-AUDIT revision in W1 frame."),
    "comp_high_risk_domain": ("RealityEngine_Machines", "M1-admission-v1", "GOV-R20", "Read riskClassification attribute from domains/domain-manifest.json."),
    "req_domain_admit": ("RealityEngine_Machines", "M1-admission-v1", "GOV-R20", "Emit admission request signal from scripts/approve-domain.sh prepare."),
    "req_epoch_swap": ("RealityEngine_Machines", "M1-admission-v1", "GOV-R20", "Emit epoch-swap request signal from scripts/approve-domain.sh deploy / domains/deployments."),
    "req_audit_pack_seal": ("RealityEngine_CI", "M1-admission-v1", "GOV-R20", "Emit audit-pack seal request from cut-release.sh / release-manifest.py."),
    "req_egress": ("localLangChainStack", "M1-admission-v1", "GOV-R21", "Emit pending-egress signal at A2A/MCP outbound boundary (GOV-R13)."),
    "egress_external_comm": ("localLangChainStack", "M1-admission-v1", "GOV-R21", "Classify outbound A2A/MCP message target as internal vs external party."),
    "egress_art50_marked": ("localLangChainStack", "M1-admission-v1", "GOV-R21", "Verify machine-readable AI provenance header at A2A/MCP boundary; log via localAssetStorageStack#38 POST /egress."),
    "gate_redteam_pass": ("RealityEngine_Machines (threat-dynamics)", "M1-admission-v1", "GOV-R23", "Published lane from peer domain threat-dynamics THR08 (admitted before this domain)."),
    "gate_source_slsa_attested": ("RealityEngine_CI", "M2-hardening-post-admission", "GOV-R09,GOV-R20", "Back with verify-build-provenance.py in M1; full SLSA/in-toto + SPIFFE/TPM attestation in M2."),
    "lane_quorum_integrity_ok": ("RealityEngine_CI", "M1-admission-v1", "GOV-R20", "Combine re_pki CRL check with QUORUM-KEYRING active org-unit diversity."),
    "mon_t13_incident_cnt": ("localAssetStorageStack", "M1-admission-v1", "GOV-R19,GOV-R20", "Feed confirmed_harm from W3 incident-triage frame return into GOV12."),
    "src_req_epoch_swap": ("RealityEngine_Machines", "M1-admission-v1", "GOV-R20", "Fixture Source mirror of req_epoch_swap for GOV06."),
    "src_quorum_integrity_ok": ("RealityEngine_CI", "M1-admission-v1", "GOV-R20", "Fixture Source mirror of lane_quorum_integrity_ok for GOV06."),
    "src_slsa_attested": ("RealityEngine_CI", "M2-hardening-post-admission", "GOV-R09,GOV-R20", "Fixture Source mirror of gate_source_slsa_attested for GOV06."),
    "mon_mu_exhaust_rate": ("RealityEngine_{CPP,LSP,Scala,Rust,GO}", "M2-hardening-post-admission", "GOV-R09,GOV-R25", "Engine conserved exposure budget telemetry (Design in V0.19); simulated Source in M1."),
    "gate_kperf_to1": ("RealityEngine_CI", "M2-hardening-post-admission", "GOV-R09,GOV-R20", "Dedicated TO-1 latency harness (Design in V0.19); corpus-parity-loop timings in M1."),
    "mon_latency_drift": ("RealityEngine_CI", "M2-hardening-post-admission", "GOV-R09,GOV-R20", "Continuous per-step latency drift vs TO-1 baseline; simulated Source in M1."),
    "mon_nearmiss_backlog": ("RealityEngine_Manager", "M1-admission-v1", "GOV-R20", "Derive unresolved near-miss K-line ratio from Manager K-line panel / archive."),
    "mon_recert_ttl_rem": ("RealityEngine_Machines", "M0-existing", "GOV-R20", "Derivable from domains/approvals/<domain>/ and domain approval tags."),
    "mon_xdomain_mu_agg": ("RealityEngine_Machines (threat-dynamics)", "M1-admission-v1", "GOV-R23", "Published lane from peer domain threat-dynamics THR10."),
    "mon_canary_drift_score": ("RealityEngine_Machines (threat-dynamics)", "M1-admission-v1", "GOV-R23", "Published lane from peer domain threat-dynamics THR09 (and localAIStack drift)."),
    "operator_approved": ("RealityEngine_Manager", "M1-admission-v1", "GOV-R20", "Operator release approval action on governance console / A2A ask resolution."),
    "operator_distinct": ("RealityEngine_Manager", "M1-admission-v1", "GOV-R20,GOV-R27", "Operator identity verification confirming distinct human principal."),
}


def build() -> tuple[dict, dict]:
    sources = json.loads((PKG / "governance-sources.json").read_text())
    catalog = json.loads((PKG / "document-asset-catalog.json").read_text())
    workflows = json.loads((PKG / "agentic-workflow-contract.json").read_text())
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())

    machines = sorted(p.stem for p in (PKG / "machines").glob("*.json"))
    asset_ids = {t["assetTypeId"] for t in catalog["assetTypes"]}
    wf_ids = {w["id"] for w in workflows["workflows"]}
    in_scope_fw = {f["id"]: f for f in FRAMEWORKS if f["status"] == "in-scope-v1"}

    # Validate internal consistency during generation
    for c in CONTROLS:
        assert c["frameworkId"] in in_scope_fw, f"{c['id']}: framework {c['frameworkId']} not in-scope-v1"
        assert set(c["requiredEvidence"]) <= asset_ids, f"{c['id']}: unknown evidence {set(c['requiredEvidence']) - asset_ids}"
        assert set(c["enforcingMachines"]) <= set(machines), f"{c['id']}: unknown machine {set(c['enforcingMachines']) - set(machines)}"
        assert set(c["workflows"]) <= wf_ids, f"{c['id']}: unknown workflow {set(c['workflows']) - wf_ids}"

    signal_rows = []
    for s in sources["signals"]:
        sig = s["signal"]
        assert sig in SIGNAL_STAGING, f"missing staging entry for signal {sig}"
        owner_repo, milestone, tracking, notes = SIGNAL_STAGING[sig]
        signal_rows.append({
            "signal": sig,
            "kind": s["kind"],
            "delivery": s["delivery"],
            "currentStatus": s["status"],
            "ownerRepo": owner_repo,
            "targetMilestone": milestone,
            "trackingFindings": [x.strip() for x in tracking.split(",") if x.strip()],
            "consumers": [c["machine"] for c in s["consumers"]],
            "simulationCovered": True,
            "notes": notes,
        })

    completion_rows = []
    for c in sources["completionSources"]:
        completion_rows.append({
            "sensorId": c["sensorId"],
            "agent": c["agent"],
            "machine": c["machine"],
            "fields": c["fields"],
            "currentStatus": c["status"],
            "ownerRepo": "localAssetStorageStack + RealityEngine_Manager + localLangChainStack",
            "targetMilestone": "M1-admission-v1",
            "trackingFindings": ["GOV-R19", "GOV-R21"],
            "notes": "Lifecycle maps step-agent frame return via responseMapping into clone/fixture completion cells.",
        })

    req_doc = {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "packageVersion": "0.2.0",
        "status": "STEP3_SOURCES_AND_REQUIREMENTS_PINNED_NOT_ADMITTED",
        "builtBy": "tools/build_requirements.py",
        "authorityDecisions": ["GOV-SD-01", "GOV-SD-14", "GOV-SD-16", "GOV-SD-18", "GOV-SD-34"],
        "baseline": {
            "edition": manifest["authoritativeBaseline"]["version"],
            "path": manifest["authoritativeBaseline"]["path"],
            "sha256": manifest["authoritativeBaseline"]["sha256"],
            "acceptance": manifest["authoritativeBaseline"]["acceptance"],
        },
        "certificationBoundary": (
            "This package produces verifiable governance evidence artifacts and deterministic machine enforcement. "
            "ISO/IEC 42001 certification is granted solely by an accredited body under ISO/IEC 42006; "
            "EU AI Act conformity assessment and Art. 73 regulatory notices are external acts."
        ),
        "frameworks": FRAMEWORKS,
        "counts": {
            "frameworksInScopeV1": sum(1 for f in FRAMEWORKS if f["status"] == "in-scope-v1"),
            "frameworksOutOfScopeV1": sum(1 for f in FRAMEWORKS if f["status"] == "out-of-scope-v1"),
            "controls": len(CONTROLS),
            "stagedInputSignals": len(signal_rows),
            "stagedCompletionSources": len(completion_rows),
            "signalsByMilestone": {
                m: sum(1 for r in signal_rows if r["targetMilestone"] == m)
                for m in ("M0-existing", "M1-admission-v1", "M2-hardening-post-admission")
            },
        },
        "controls": CONTROLS,
        "producerStaging": {
            "rule": (
                "GOV-SD-16: simulated Sources cover every signal during offline and parity testing; "
                "M1-admission-v1 producers are required for the live DOMAIN_INTEGRATION_RUNNER gate; "
                "M2-hardening-post-admission Design producers remain explicitly simulated until implemented."
            ),
            "inputSignals": signal_rows,
            "completionSources": completion_rows,
        },
    }

    # Build per-machine source-reference-map.json
    machine_wf: dict[str, list[str]] = {m: [] for m in machines}
    for w in workflows["workflows"]:
        for st in w["steps"]:
            stem = Path(st["template"]).stem
            if w["id"] not in machine_wf[stem]:
                machine_wf[stem].append(w["id"])
        for fx in w["fixtures"]:
            stem = Path(fx).stem
            if w["id"] not in machine_wf[stem]:
                machine_wf[stem].append(w["id"])
    machine_wf["GOV00_governance-verdict-aggregator"] = ["W3", "W5"]

    ref_entries = []
    for m in machines:
        ctls = [c for c in CONTROLS if m in c["enforcingMachines"]]
        assert ctls, f"{m}: no mapped controls"
        fws = sorted({c["frameworkId"] for c in ctls})
        refs = [f"{c['frameworkId']}:{c['reference']}" for c in ctls]
        ev = sorted({a for c in ctls for a in c["requiredEvidence"]})
        ref_entries.append({
            "machineId": m,
            "workflows": machine_wf[m],
            "controlIds": [c["id"] for c in ctls],
            "frameworks": fws,
            "requiredReferences": refs,
            "evidenceAssetTypeIds": ev,
        })

    map_doc = {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "builtBy": "tools/build_requirements.py",
        "scope": "Pinned framework source-reference map per machine (GOV-SD-14, GOV-R28); not external certification.",
        "machineCount": len(ref_entries),
        "machines": ref_entries,
    }
    return req_doc, map_doc


def render(obj: dict) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    req_doc, map_doc = build()
    out = {REQ_OUT: render(req_doc), MAP_OUT: render(map_doc)}
    if "--check" in sys.argv[1:]:
        stale = [p.name for p, txt in out.items() if not p.exists() or p.read_text() != txt]
        if stale:
            print("FAIL: not reproducible from tools/build_requirements.py: " + ", ".join(stale))
            return 1
        print("PASS: requirements reproducible")
        return 0
    for p, txt in out.items():
        p.write_text(txt)
    print(f"wrote {REQ_OUT.name} ({req_doc['counts']['controls']} controls, "
          f"{req_doc['counts']['stagedInputSignals']} signals, {req_doc['counts']['stagedCompletionSources']} completions) "
          f"and {MAP_OUT.name} ({map_doc['machineCount']} machines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
