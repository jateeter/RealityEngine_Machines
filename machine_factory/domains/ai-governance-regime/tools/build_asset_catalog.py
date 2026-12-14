#!/usr/bin/env python3
"""Build the ai-governance-regime document asset catalog (step 4).

    python3 tools/build_asset_catalog.py           # write the two files
    python3 tools/build_asset_catalog.py --check   # fail if they differ

Writes document-asset-catalog.json and document-dependencies.json from the
type definitions below. The definitions are this package's design; the
required fields of every type mapped to a received contract are checked
against that contract, so nothing a received input requires is dropped
silently:

  * schemas/governance-asset-shapes.shacl.ttl, the SHACL shapes (received);
  * intake/AUDITOR-EVIDENCE-PACK-SCHEMAS.md, the draft evidence-pack schemas
    (received; drafts, not authoritative, GOV-SD-27).

Both are parsed here and their field lists recorded beside each type
(fieldBasis), so a reader sees where every field came from and where the two
inputs disagree; `settled` says what became of a received field the
contract does not require.

Each type's required fields, RDF class and settled fields come from the
authoritative contracts in tools/governance_contracts.py (GOV-SD-29), which
tools/build_contracts.py turns into the schemas, the release shapes and the
templates. Each type names its schema (GOV-SD-25, GOV-SD-27): a path in
schemas/, an $id under https://opencommons.org/schemas/reality-engine/ with
no version segment, and the version in its schemaVersion field.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def _contracts():
    import importlib.util
    spec = importlib.util.spec_from_file_location("governance_contracts", PKG / "tools" / "governance_contracts.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CONTRACTS = _contracts()
CATALOG = PKG / "document-asset-catalog.json"
DEPENDENCIES = PKG / "document-dependencies.json"
SHACL = PKG / "schemas" / "governance-asset-shapes.shacl.ttl"
DRAFTS = PKG / "intake" / "AUDITOR-EVIDENCE-PACK-SCHEMAS.md"

SCHEMA_ID_BASE = "https://opencommons.org/schemas/reality-engine/"
# localAssetStorageStack lifecycle/src/frames.js HEAD: the document states the
# asset lifecycle implements. A lifecycle-managed asset type uses these.
LIFECYCLE_STATES = ["DRAFT", "IN_REVIEW", "APPROVED", "STALE", "CLOSED", "ABANDONED"]
ENVELOPE = {"@context", "@id", "@type"}

# storage: where a revision of the type lives.
#   pod-asset      - a document in the frame, through the asset lifecycle;
#   frame-return   - the step's return in the frame, not a POD document;
#   lifecycle-log  - the lifecycle's hash-chained record (GOV-R26);
#   external       - produced outside the package (the regression harness);
#   open           - not decided (see the finding named in storageNote).
STORAGE = {"pod-asset", "frame-return", "lifecycle-log", "external", "open"}

TYPES = [
    # ---- W1 domain admission ------------------------------------------------
    {
        "assetTypeId": "TASK-SUFFICIENCY-ANALYSIS",
        "title": "Task-sufficiency analysis: every declared hazard fiber-saturated or exposure-bounded",
        "workflows": ["W1"],
        "producer": {"kind": "agent", "machine": "GOV02_task-sufficiency-gate", "agent": "aigov-hazard-sufficiency-analyst"},
        "approval": "distinct-human sign-off (T15)",
        "storage": "pod-asset",
        "fieldBasis": [{"shacl": "DeclaredHazardEntry"}, {"draftPart": "TaskSufficiencyAndImpactDossier", "fields": ["re:formalSufficiencyAnalysis"]}],
        "completionSensor": "aigov.gov02.hazard-sufficiency-analyst.completion",
    },
    {
        "assetTypeId": "IMPACT-ASSESSMENT",
        "title": "ISO/IEC 42005 AI system impact assessment",
        "workflows": ["W1"],
        "producer": {"kind": "agent", "machine": "GOV01_impact-dossier-lifecycle", "agent": "aigov-dossier-preparer"},
        "approval": "distinct-human approval (T15)",
        "storage": "pod-asset",
        "closesSignal": "comp_iso42005_signed",
        "fieldBasis": [{"draftPart": "TaskSufficiencyAndImpactDossier", "fields": ["re:regulatoryClassification", "re:impactAssessments"]}, {"agent": "aigov-dossier-preparer: mark every unsettled section unresolved"}],
        "completionSensor": "aigov.gov01.dossier-preparer.completion",
    },
    {
        "assetTypeId": "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT",
        "title": "EU AI Act Art. 27 fundamental rights impact assessment (FRIA)",
        "workflows": ["W1"],
        "producer": {"kind": "agent", "machine": "GOV01_impact-dossier-lifecycle", "agent": "aigov-dossier-preparer"},
        "approval": "distinct-human approval (T15)",
        "storage": "pod-asset",
        "closesSignal": "comp_eu_fria_signed",
        "fieldBasis": [{"draftPart": "TaskSufficiencyAndImpactDossier", "fields": ["re:regulatoryClassification", "re:impactAssessments"]}, {"agent": "aigov-dossier-preparer: draft the FRIA; mark unsettled sections unresolved"}],
        "completionSensor": "aigov.gov01.dossier-preparer.completion",
    },
    {
        "assetTypeId": "BIAS-AUDIT",
        "title": "Data-lineage and socio-technical bias audit",
        "workflows": ["W1"],
        "producer": {"kind": "agent", "machine": "GOV03_socio-technical-bias-audit", "agent": "aigov-bias-audit-preparer"},
        "approval": "auditor sign-off",
        "storage": "pod-asset",
        "closesSignal": "comp_bias_audit_signed",
        "applicability": "high-risk domains only (GOV03 [req and high-risk], comp_high_risk_domain)",
        "fieldBasis": [{"workflow": "CONNECTED_WORKFLOW.md W1: data lineage and bias audit draft"}],
        "completionSensor": "aigov.gov03.bias-audit-preparer.completion",
    },
    {
        "assetTypeId": "TASK-SUFFICIENCY-DOSSIER",
        "title": "Task-sufficiency and impact dossier: the approved parts, assembled and signed",
        "workflows": ["W1", "W5", "W7"],
        "producer": {"kind": "agent", "machine": "GOV01_impact-dossier-lifecycle", "agent": "aigov-dossier-preparer"},
        "approval": "distinct-human approval (T15); recertification lease (W7)",
        "storage": "pod-asset",
        "primaryFor": {"shacl": "TaskSufficiencyAndImpactDossier", "draft": "TaskSufficiencyAndImpactDossier"},
        "fieldBasis": [{"shacl": "TaskSufficiencyAndImpactDossier"}, {"shacl": "DossierSignOff"}, {"draft": "TaskSufficiencyAndImpactDossier"}],
        "schemaSlug": "task-sufficiency-dossier",
    },
    {
        "assetTypeId": "AIBOM",
        "title": "AI bill of materials: models, quantizations, taps, dictionaries and runtime digests",
        "workflows": ["W1", "W2", "W5"],
        "producer": {"kind": "agent", "machine": "GOV05_aibom-provenance-pin", "agent": "aigov-aibom-assembler"},
        "approval": "none: the AIBOM verifier decides (gate_aibom_pinned)",
        "storage": "pod-asset",
        "primaryFor": {"shacl": "AIBOMManifest", "draft": "AIBOMManifest"},
        "fieldBasis": [{"shacl": "AIBOMManifest"}, {"draft": "AIBOMManifest"}, {"agent": "aigov-aibom-assembler: report unpinned items"}],
        "completionSensor": "aigov.gov05.aibom-assembler.completion",
        "schemaSlug": "aibom-manifest",
    },
    # ---- W2 rule-epoch promotion -------------------------------------------
    {
        "assetTypeId": "CANDIDATE-RULE-SET",
        "title": "Provisional candidate rule bundle for a new rule epoch",
        "workflows": ["W2", "W3"],
        "producer": {"kind": "agent-or-human", "machine": "GOV09_near-miss-backlog-enforcer", "agent": "aigov-near-miss-triage"},
        "approval": "none: provisional until the replay passes and parity holds (GOV-SD-32)",
        "storage": "frame-return",
        "storageNote": "provisional sets are never memorialized in the POD (GOV-SD-32): the triage agent drafts them into its frame's return, and W2 replays and certifies them from there",
        "fieldBasis": [{"agent": "aigov-near-miss-triage: draft candidate rules for a W2 frame"}],
    },
    {
        "assetTypeId": "REPLAY-REPORT",
        "title": "Sandbox replay of the candidate rules over near-miss K-lines",
        "workflows": ["W2"],
        "producer": {"kind": "agent", "machine": "GOV04_rule-epoch-promotion", "agent": "aigov-replay-analyst"},
        "approval": "none: the machine decides (replay-pass, replay-fail)",
        "storage": "frame-return",
        "storageNote": "the analyst writes the step's return, not a POD document (it holds no pod.write)",
        "fieldBasis": [{"workflow": "CONNECTED_WORKFLOW.md W2: report fires and silences"}],
        "completionSensor": "aigov.gov04.replay-analyst.completion",
    },
    {
        "assetTypeId": "PARITY-CERTIFICATE",
        "title": "5-of-5 parity and timing certificate",
        "workflows": ["W2", "W5"],
        "producer": {"kind": "external", "system": "RealityEngine_CI regression-test.sh parity stages (gate_5of5_parity)"},
        "approval": "none: a regression record",
        "storage": "external",
        "storageNote": "the regression run report today; the certificate producer is a Source to build (GOV-R20)",
        "primaryFor": {"draft": "CrossRuntimeParityAndTimingCertificate"},
        "fieldBasis": [{"draft": "CrossRuntimeParityAndTimingCertificate"}],
        "schemaSlug": "kperf-parity-cert",
    },
    {
        "assetTypeId": "PROVEN-RULE-SET",
        "title": "Proven rule bundle: a candidate whose replay passed and whose parity holds",
        "workflows": ["W2"],
        "producer": {"kind": "agent-or-human", "machine": "GOV09_near-miss-backlog-enforcer", "agent": "aigov-near-miss-triage"},
        "approval": "the W2 approval quorum signs it (QUORUM-LEDGER)",
        "storage": "pod-asset",
        "storageNote": "written into the W2 frame by the near-miss triage agent, which holds pod.write for proven sets only (GOV-SD-32)",
        "fieldBasis": [{"agent": "aigov-near-miss-triage: write a proven rule set to the POD"}, {"draftPart": "GovernanceQuorumAndReleaseLedger", "fields": ["candidateBundleUri", "candidateBundleSha256"]}],
    },
    {
        "assetTypeId": "QUORUM-LEDGER",
        "title": "Governance approval quorum and release-envelope ledger",
        "workflows": ["W2", "W5"],
        "producer": {"kind": "agent", "machine": "GOV06_quorum-consensus-monitor", "agent": "aigov-quorum-bundle-assembler"},
        "approval": "q-of-n signers by org unit (approval quorum, GOV-SD-13)",
        "storage": "pod-asset",
        "storageNote": "written into the W2 frame by the assembler, which holds pod.write (GOV-SD-30)",
        "primaryFor": {"draft": "GovernanceQuorumAndReleaseLedger"},
        "fieldBasis": [{"draft": "GovernanceQuorumAndReleaseLedger"}, {"shacl": "QuorumPolicy", "as": "quorumPolicy"}],
        "schemaSlug": "quorum-ledger",
    },
    # ---- W3 runtime assurance ----------------------------------------------
    {
        "assetTypeId": "INCIDENT-TRIAGE-SUMMARY",
        "title": "Breach triage summary and confirmed-harm finding",
        "workflows": ["W3"],
        "producer": {"kind": "agent", "machine": "GOV07_exposure-budget-watchdog", "agent": "aigov-incident-triage"},
        "approval": "operator decides containment",
        "storage": "frame-return",
        "storageNote": "the return of the W3 episode frame (GOV-SD-31); the agent advises and holds no pod.write",
        "fieldBasis": [{"agent": "aigov-incident-triage: write a triage summary and the confirmed_harm finding"}, {"workflow": "CONNECTED_WORKFLOW.md W3: summarize the breach from K-lines; propose containment"}],
        "completionSensor": "aigov.gov07.incident-triage.completion",
    },
    {
        "assetTypeId": "NEAR-MISS-CLASSIFICATION",
        "title": "Near-miss K-line classification and resolution",
        "workflows": ["W3"],
        "producer": {"kind": "agent", "machine": "GOV09_near-miss-backlog-enforcer", "agent": "aigov-near-miss-triage"},
        "approval": "review of candidate rules happens in W2",
        "storage": "frame-return",
        "storageNote": "the return of the W3 episode frame (GOV-SD-31); the agent advises and holds no pod.write",
        "fieldBasis": [{"agent": "aigov-near-miss-triage: classify near-miss K-lines"}, {"workflow": "CONNECTED_WORKFLOW.md W3: resolved-count"}],
        "completionSensor": "aigov.gov09.near-miss-triage.completion",
    },
    # ---- W4 egress transparency --------------------------------------------
    {
        "assetTypeId": "EGRESS-PROVENANCE-LOG",
        "title": "Egress provenance and transparency log (Art. 50)",
        "workflows": ["W4", "W5"],
        "producer": {"kind": "agent", "machine": "GOV10_synthetic-transparency-gate", "agent": "aigov-egress-provenance-tagger"},
        "approval": "release of a held message by a human",
        "storage": "lifecycle-log",
        "writer": "localAssetStorageStack lifecycle, after GOV10 decides, off the release path (GOV-SD-28); the lifecycle side is still to build",
        "primaryFor": {"draft": "EgressProvenanceAndTransparencyLog"},
        "fieldBasis": [{"draft": "EgressProvenanceAndTransparencyLog"}],
        "completionSensor": "aigov.gov10.egress-provenance-tagger.completion",
        "schemaSlug": "egress-log",
    },
    # ---- W5 incident and audit ---------------------------------------------
    {
        "assetTypeId": "INCIDENT-ARCHIVE",
        "title": "K-line near-miss and serious incident archive",
        "workflows": ["W5"],
        "producer": {"kind": "agent", "machine": "GOV12_serious-incident-responder", "agent": "aigov-incident-responder"},
        "approval": "a human closes the incident",
        "storage": "pod-asset",
        "primaryFor": {"draft": "KlineNearMissAndSeriousIncidentArchive"},
        "fieldBasis": [{"draft": "KlineNearMissAndSeriousIncidentArchive"}],
        "completionSensor": "aigov.gov12.incident-responder.completion",
        "schemaSlug": "incident-archive",
    },
    {
        "assetTypeId": "SERIOUS-INCIDENT-NOTICE",
        "title": "EU AI Act Art. 73 serious incident notice",
        "workflows": ["W5"],
        "producer": {"kind": "agent", "machine": "GOV12_serious-incident-responder", "agent": "aigov-incident-responder"},
        "approval": "a human files the notice",
        "storage": "pod-asset",
        "fieldBasis": [{"agent": "aigov-incident-responder: draft the statutory notice"}, {"workflow": "CONNECTED_WORKFLOW.md W5: draft the Art. 73 notice, keep the clock; file the notice"}],
        "completionSensor": "aigov.gov12.incident-responder.completion",
    },
    {
        "assetTypeId": "CONTINUATION-RECEIPT-LEDGER",
        "title": "Durable write-ahead record: hash-chained continuation receipts",
        "workflows": ["W1", "W2", "W5", "W6"],
        "producer": {"kind": "lifecycle", "system": "localAssetStorageStack lifecycle hash-chained log (GOV-R26)"},
        "approval": "none: an append-only record",
        "storage": "lifecycle-log",
        "primaryFor": {"draft": "ContinuationReceipt"},
        "fieldBasis": [{"draft": "ContinuationReceipt"}, {"shacl": "ReceiptChainHead"}],
        "schemaSlug": "continuation-receipt",
    },
    {
        "assetTypeId": "STATEMENT-OF-APPLICABILITY",
        "title": "ISO/IEC 42001 Statement of Applicability",
        "workflows": ["W5"],
        "producer": {"kind": "agent", "machine": "GOV13_control-crosswalk-assembler", "agent": "aigov-control-crosswalk-assembler"},
        "approval": "preparer, a distinct approver and the external lead auditor",
        "storage": "pod-asset",
        "receivedTemplate": "templates/ISO42001-STATEMENT-OF-APPLICABILITY.md",
        "fieldBasis": [{"template": "templates/ISO42001-STATEMENT-OF-APPLICABILITY.md: header, sections 1-3"}],
    },
    {
        "assetTypeId": "AUDITOR-EVIDENCE-PACK",
        "title": "Sealed auditor evidence pack",
        "workflows": ["W5"],
        "producer": {"kind": "agent", "machine": "GOV13_control-crosswalk-assembler", "agent": "aigov-control-crosswalk-assembler"},
        "approval": "an external auditor verifies; a distinct human seals",
        "storage": "pod-asset",
        "idTemplate": "{podBase}/audit/audit-pack-{epochId}.jsonld",
        "idTemplateDecision": "GOV-SD-26",
        "primaryFor": {"shacl": "AuditorEvidencePack"},
        "fieldBasis": [{"shacl": "AuditorEvidencePack"}, {"draftExample": "audit-pack-{epochId}.jsonld manifest: re:instanceUUID, re:ruleEpoch, re:compiledAt"}],
        "completionSensor": "aigov.gov13.control-crosswalk-assembler.completion",
        "schemaSlug": "auditor-evidence-pack",
    },
    # ---- W6 hardening -------------------------------------------------------
    {
        "assetTypeId": "EMERGENCY-EPOCH-RECORD",
        "title": "Break-glass emergency epoch and its lease",
        "workflows": ["W6"],
        "producer": {"kind": "agent", "machine": "GOV15_break-glass-emergency-override", "agent": "aigov-break-glass-coordinator"},
        "approval": "two root-token holders activate; the quorum ratifies in W2",
        "storage": "pod-asset",
        "storageNote": "written into the emergency frame by the coordinator, which holds pod.write (GOV-SD-30); the received shapes modelled it as a frame (re:EmergencyEpochOverrideFrame)",
        "primaryFor": {"shacl": "EmergencyEpochOverrideFrame"},
        "receivedClasses": ["re:EmergencyEpochOverrideFrame"],
        "fieldBasis": [{"shacl": "EmergencyEpochOverrideFrame"}],
        "completionSensor": "aigov.gov15.break-glass-coordinator.completion",
    },
    {
        "assetTypeId": "QUORUM-KEYRING",
        "title": "Approval-quorum keyring and its rotation",
        "workflows": ["W6"],
        "producer": {"kind": "agent", "machine": "GOV17_quorum-key-revocation-lifecycle", "agent": "aigov-key-rotation-coordinator"},
        "approval": "the approval quorum approves the rotation",
        "storage": "pod-asset",
        "primaryFor": {"shacl": "QuorumKeyring"},
        "fieldBasis": [{"shacl": "QuorumKeyring"}, {"shacl": "QuorumMemberKey", "as": "members"}, {"agent": "aigov-key-rotation-coordinator: invalidate continuations signed by the revoked principal"}],
        "completionSensor": "aigov.gov17.key-rotation-coordinator.completion",
    },
]

# Agent work that produces no governed document, with the reason.
NOT_ASSETS = [
    {"agent": "aigov-diff-renderer", "machine": "GOV11_human-review-anti-bias-gate", "reason": "renders the canonical diff of the pinned revision for review; the lane_diff_rendered observation is the record, not a document"},
    {"agent": "aigov-delegation-clamp", "machine": "GOV16_cross-domain-delegation-cap", "reason": "acts on A2A delegation depth after approval; its completion is the record"},
    {"agent": "aigov-renewal-scheduler", "machine": "GOV14_periodic-recertification-timer", "reason": "opens a W1 renewal frame carrying the last approved TASK-SUFFICIENCY-DOSSIER; it writes no document of its own"},
]

# SHACL shapes with a target class that are frame contracts, not documents.
FRAME_CONTRACTS = [
    {"shacl": "GovernanceAssetFrame", "rdfClass": "re:GovernanceAssetFrame", "heldBy": "localAssetStorageStack lifecycle", "reason": "the frame that holds a workflow's documents, continuations and receipt-chain head"},
]

# Dependency edges: downstream consumes the current approved revision of
# upstream; a new upstream revision makes downstream STALE.
EDGES = [
    ("TASK-SUFFICIENCY-ANALYSIS", "TASK-SUFFICIENCY-DOSSIER", "assembly: the dossier carries the approved part"),
    ("IMPACT-ASSESSMENT", "TASK-SUFFICIENCY-DOSSIER", "assembly"),
    ("FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT", "TASK-SUFFICIENCY-DOSSIER", "assembly"),
    ("BIAS-AUDIT", "TASK-SUFFICIENCY-DOSSIER", "assembly, when the domain is high-risk"),
    ("CANDIDATE-RULE-SET", "REPLAY-REPORT", "the replay runs the candidate rules"),
    ("CANDIDATE-RULE-SET", "PARITY-CERTIFICATE", "W2 order: replay, then parity, of the candidate"),
    ("CANDIDATE-RULE-SET", "PROVEN-RULE-SET", "the proven set is the candidate's bytes, once proven (GOV-SD-32)"),
    ("REPLAY-REPORT", "PROVEN-RULE-SET", "proven only after REPLAY_PASS"),
    ("PARITY-CERTIFICATE", "PROVEN-RULE-SET", "proven only while parity holds"),
    ("PROVEN-RULE-SET", "QUORUM-LEDGER", "the ledger signs candidateBundleSha256, the proven set's bytes"),
    ("REPLAY-REPORT", "QUORUM-LEDGER", "W2 order: signatures follow replay"),
    ("PARITY-CERTIFICATE", "QUORUM-LEDGER", "W2 order: signatures follow parity"),
    ("AIBOM", "QUORUM-LEDGER", "W2 order: signatures follow the AIBOM"),
    ("QUORUM-KEYRING", "QUORUM-LEDGER", "signatures verify against the current keyring"),
    ("QUORUM-KEYRING", "EMERGENCY-EPOCH-RECORD", "GOV15 requires clean keys"),
    ("INCIDENT-ARCHIVE", "SERIOUS-INCIDENT-NOTICE", "the notice reports the archived incident"),
    ("TASK-SUFFICIENCY-DOSSIER", "AUDITOR-EVIDENCE-PACK", "pack receipt 1"),
    ("AIBOM", "AUDITOR-EVIDENCE-PACK", "pack receipt 2"),
    ("CONTINUATION-RECEIPT-LEDGER", "AUDITOR-EVIDENCE-PACK", "pack receipt 3"),
    ("QUORUM-LEDGER", "AUDITOR-EVIDENCE-PACK", "pack receipt 4"),
    ("PARITY-CERTIFICATE", "AUDITOR-EVIDENCE-PACK", "pack receipt 5"),
    ("EGRESS-PROVENANCE-LOG", "AUDITOR-EVIDENCE-PACK", "pack receipt 6"),
    ("INCIDENT-ARCHIVE", "AUDITOR-EVIDENCE-PACK", "pack receipt 7"),
    ("STATEMENT-OF-APPLICABILITY", "AUDITOR-EVIDENCE-PACK", "the crosswalk the pack is assembled against"),
]

# Crosswalk pinned by published edition identifier in source-requirements.json
# (GOV-SD-14, GOV-R28; fixes GOV-R22 filing of A.3.2-A.3.3, A.6.2.8 and A.9.2-A.9.4).
FRAMEWORK_REFS = {
    "TASK-SUFFICIENCY-ANALYSIS": {"iso42001": ["A.5.2", "A.6.2.2"], "euAiAct": ["Art. 9"]},
    "IMPACT-ASSESSMENT": {"iso42001": ["A.5.2", "A.5.3", "A.5.4", "A.5.5"], "iso42005": ["Cl. 5-7"], "euAiAct": []},
    "FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT": {"iso42001": [], "euAiAct": ["Art. 27"]},
    "BIAS-AUDIT": {"iso42001": ["A.7.2", "A.7.3", "A.7.4", "A.7.5"], "euAiAct": ["Art. 10"]},
    "TASK-SUFFICIENCY-DOSSIER": {"iso42001": ["A.2.2", "A.3.2", "A.5.2", "A.5.3", "A.5.4", "A.5.5"], "iso42005": ["Cl. 5-7"], "euAiAct": ["Art. 9", "Art. 27"]},
    "AIBOM": {"iso42001": ["A.4.2", "A.4.3", "A.7.2", "A.7.3", "A.7.4", "A.7.5", "A.10.2"], "euAiAct": ["Art. 10", "Art. 11", "Art. 53", "Annex IV"]},
    "CANDIDATE-RULE-SET": {"iso42001": ["A.6.1.2", "A.6.1.3"], "euAiAct": []},
    "REPLAY-REPORT": {"iso42001": ["A.6.1.2", "A.6.1.3"], "euAiAct": []},
    "PARITY-CERTIFICATE": {"iso42001": ["A.4.2", "A.6.1.3", "A.6.2.2", "A.6.2.3"], "euAiAct": ["Art. 15(1)", "Art. 15(2)", "Art. 15(3)"]},
    "PROVEN-RULE-SET": {"iso42001": ["A.6.1.3"], "euAiAct": ["Art. 15(1)", "Art. 17"]},
    "QUORUM-LEDGER": {"iso42001": ["A.2.2", "A.3.2", "A.3.3", "A.6.1.3", "A.6.2.4", "A.6.2.6"], "euAiAct": ["Art. 14", "Art. 15(4)", "Art. 17"]},
    "INCIDENT-TRIAGE-SUMMARY": {"iso42001": ["A.9.2", "A.9.3", "A.9.4"], "euAiAct": ["Art. 72"]},
    "NEAR-MISS-CLASSIFICATION": {"iso42001": ["A.9.2", "A.9.3", "A.9.4"], "euAiAct": ["Art. 72"]},
    "EGRESS-PROVENANCE-LOG": {"iso42001": ["A.8.2", "A.8.3", "A.8.4", "A.8.5"], "euAiAct": ["Art. 13", "Art. 50"]},
    "INCIDENT-ARCHIVE": {"iso42001": ["Clause 10.2", "A.3.3", "A.6.2.7", "A.9.4"], "euAiAct": ["Art. 72", "Art. 73"]},
    "SERIOUS-INCIDENT-NOTICE": {"iso42001": ["A.8.4"], "euAiAct": ["Art. 73"]},
    "CONTINUATION-RECEIPT-LEDGER": {"iso42001": ["A.6.2.6", "A.6.2.8", "Clause 9.1"], "euAiAct": ["Art. 12", "Art. 14", "Art. 26(2)", "Art. 26(6)"]},
    "STATEMENT-OF-APPLICABILITY": {"iso42001": ["A.2.2", "A.6.2.7", "Clause 9.1"], "euAiAct": ["Art. 11"]},
    "AUDITOR-EVIDENCE-PACK": {"iso42001": ["A.6.2.7", "A.6.2.8", "Clause 9.1", "Clause 10.2"], "euAiAct": ["Art. 12", "Art. 14"]},
    "EMERGENCY-EPOCH-RECORD": {"iso42001": ["A.6.2.4", "A.6.2.5"], "euAiAct": ["Art. 15(4)", "Art. 17"]},
    "QUORUM-KEYRING": {"iso42001": ["A.3.2", "A.10.2"], "euAiAct": ["Art. 15(4)", "Art. 17"]},
}
FRAMEWORK_STATUS = "pinned by edition identifier in source-requirements.json (step 3, GOV-SD-14, GOV-R28); licensed external standard text not copied; external certification out of engine scope"


# ---- received-contract parsing ---------------------------------------------

def _top_level_properties(block: str) -> list[str]:
    """Paths of the shape's own sh:property entries with sh:minCount >= 1.

    Brackets and parentheses are counted outside string literals, so a
    pattern such as "[a-f0-9]{64}" does not end a property early, and
    properties inside sh:or alternatives (depth > 0) are not the shape's own.
    """
    required = []
    i, depth, n = 0, 0, len(block)
    while i < n:
        if block.startswith('"""', i):
            i = block.index('"""', i + 3) + 3
            continue
        c = block[i]
        if c == '"':
            j = i + 1
            while block[j] != '"':
                j += 2 if block[j] == "\\" else 1
            i = j + 1
            continue
        if depth == 0 and block.startswith("sh:property", i):
            start = block.index("[", i)
            j, d = start, 0
            while True:
                if block.startswith('"""', j):
                    j = block.index('"""', j + 3) + 3
                    continue
                ch = block[j]
                if ch == '"':
                    k = j + 1
                    while block[k] != '"':
                        k += 2 if block[k] == "\\" else 1
                    j = k + 1
                    continue
                if ch == "[":
                    d += 1
                elif ch == "]":
                    d -= 1
                    if d == 0:
                        break
                j += 1
            body = block[start + 1:j]
            path = re.search(r"sh:path re:(\w+)", body)
            mc = re.search(r"sh:minCount (\d+)", body)
            if path and mc and int(mc.group(1)) >= 1:
                required.append(path.group(1))
            i = j + 1
            continue
        if c in "[(":
            depth += 1
        elif c in "])":
            depth -= 1
        i += 1
    return required


def shacl_shapes() -> dict:
    text = SHACL.read_text()
    shapes = {}
    for m in re.finditer(r"^re:(\w+)Shape\n(.*?)(?=^re:\w+Shape\n|\Z)", text, re.S | re.M):
        name, block = m.group(1), m.group(2)
        target = re.search(r"sh:targetClass re:(\w+)", block)
        shapes[name] = {"targetClass": target.group(1) if target else None,
                        "required": _top_level_properties(block)}
    return shapes


def draft_schemas() -> dict:
    text = DRAFTS.read_text()
    for esc in ("[", "]", "$", "#", "_", "-", ".", ":", "|"):
        text = text.replace("\\" + esc, esc)
    drafts = {}
    pattern = r'"title": "(\w+)",\s*"type": "object",\s*"required": \[(.*?)\]'
    for m in re.finditer(pattern, text, re.S):
        drafts[m.group(1)] = [f.strip().strip('"') for f in m.group(2).split(",") if f.strip()]
    return drafts


def bare(field: str) -> str:
    return field[3:] if field.startswith("re:") else field


# ---- build -----------------------------------------------------------------

def build() -> tuple[dict, dict]:
    shapes, drafts = shacl_shapes(), draft_schemas()
    assets = []
    for t in TYPES:
        a = {k: v for k, v in t.items() if k not in ("fieldBasis", "schemaSlug")}
        ct = CONTRACTS.TYPES[t["assetTypeId"]]
        a["rdfClass"] = "re:" + ct["rdfClass"]
        a["requiredFields"] = CONTRACTS.required(ct)
        a["settled"] = ct.get("settled", [])
        basis = []
        for b in t["fieldBasis"]:
            b = dict(b)
            if "shacl" in b:
                b["fields"] = shapes[b["shacl"]]["required"]
            elif "draft" in b:
                b["fields"] = [f for f in drafts[b["draft"]] if f not in ENVELOPE]
            basis.append(b)
        a["fieldBasis"] = basis
        a["lifecycle"] = LIFECYCLE_STATES if t["storage"] == "pod-asset" else None
        slug = t.get("schemaSlug") or t["assetTypeId"].lower()
        a["schema"] = {"path": f"schemas/{slug}.schema.json", "$id": SCHEMA_ID_BASE + f"{slug}.schema.json",
                       "version": CONTRACTS.VERSION, "versionIn": "field (schemaVersion)", "status": "written",
                       "decisions": ["GOV-SD-25", "GOV-SD-27", "GOV-SD-29"]}
        a["template"] = {"path": f"templates/{slug}.md", "version": CONTRACTS.TEMPLATE_VERSION}
        refs = FRAMEWORK_REFS.get(t["assetTypeId"])
        a["frameworkRefs"] = dict(refs, status=FRAMEWORK_STATUS) if refs else None
        a["dependsOn"] = sorted(u for u, d, _ in EDGES if d == t["assetTypeId"])
        assets.append(a)
    catalog = {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "packageVersion": "0.2.0",
        "status": "DESIGN_ONLY_NOT_ADMITTED",
        "step": "4, asset catalog (PACKAGE_STATUS.md)",
        "builtBy": "tools/build_asset_catalog.py",
        "contracts": {
            "shacl": "schemas/governance-asset-shapes.shacl.ttl (received)",
            "drafts": "intake/AUDITOR-EVIDENCE-PACK-SCHEMAS.md (received drafts, not authoritative, GOV-SD-27)",
            "requiredFieldsRule": "required fields are the authoritative contract's (tools/governance_contracts.py, GOV-SD-29); a field a received contract requires is either required here or listed under the type's `settled` with what became of it",
            "shapes": "releases/v0.0.3/governance-asset-shapes.ttl (generated from the schemas)",
        },
        "lifecycleStates": {"states": LIFECYCLE_STATES, "source": "localAssetStorageStack lifecycle/src/frames.js HEAD"},
        "creationPolicy": "Agents draft only from the frame's pinned inputs; a section the evidence does not settle stays explicitly unresolved. No agent approves, resumes, signs or closes (T15); approvals are distinct humans or the named quorum.",
        "evidencePolicy": "Never generate a surrogate signature, receipt, certificate or approval. A receipt is copied from its producer with its hash, never re-created.",
        "assetTypes": assets,
        "notAssets": NOT_ASSETS,
        "frameContracts": FRAME_CONTRACTS,
    }
    deps = {
        "schemaVersion": "1.0.0",
        "domain": "ai-governance-regime",
        "builtBy": "tools/build_asset_catalog.py",
        "meaning": "downstream consumes the current approved revision of upstream; a new upstream revision makes downstream STALE",
        "nodes": [t["assetTypeId"] for t in TYPES],
        "edges": [{"upstream": u, "downstream": d, "basis": why} for u, d, why in EDGES],
    }
    return catalog, deps


def render(value: dict) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    catalog, deps = build()
    out = {CATALOG: render(catalog), DEPENDENCIES: render(deps)}
    if "--check" in sys.argv[1:]:
        stale = [p.name for p, text in out.items() if not p.exists() or p.read_text() != text]
        if stale:
            print("FAIL: not reproducible from tools/build_asset_catalog.py: " + ", ".join(stale))
            return 1
        print("PASS: catalog reproducible")
        return 0
    for p, text in out.items():
        p.write_text(text)
    print(f"wrote {CATALOG.name} ({len(catalog['assetTypes'])} asset types) and {DEPENDENCIES.name} ({len(deps['edges'])} edges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
