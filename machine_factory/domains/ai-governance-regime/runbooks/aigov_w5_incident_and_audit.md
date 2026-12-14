# aigov_w5_incident_and_audit: Serious Incident Response & Auditor Evidence Pack Stewardship (W5)

- **Workflow:** `W5` — Incident and audit
- **Accountable role:** AIGOV::Incident & Audit Evidence Lead
- **Independent reviewer:** AIGOV::Chief Risk Officer / Independent Audit Signer (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w5-incident-and-audit:v1`
- **Frame contract:** an incident frame; an audit-pack frame per release or audit
- **Opened by:** GOV00 TRIGGER_INCIDENT, a release, or an audit request
- **Governs:** Art. 73 notices; cut-release.sh and release-manifest.py
- **Gate:** a release is cut only with a sealed evidence pack

## Mission

Contain and archive serious incidents (GOV12), maintain the ISO/IEC 42001 Statement of Applicability, and assemble sealed RFC 8785 / Ed25519 auditor evidence packs (GOV13) for releases and external Stage 2 audits.

## Scope: Machines, Agents and Controls

- **Machines (4):** `GOV00_governance-verdict-aggregator`, `GOV12_serious-incident-responder`, `GOV13_control-crosswalk-assembler`, `GOV11_human-review-anti-bias-gate`
- **Agents (3):** `aigov-incident-responder`, `aigov-control-crosswalk-assembler`, `aigov-diff-renderer`
- **Pinned controls (13):** `GOV-CTL-02` (ISO-IEC-42001 A.3.2-A.3.3), `GOV-CTL-07` (ISO-IEC-42001 A.6.2.2-A.6.2.5), `GOV-CTL-08` (ISO-IEC-42001 A.6.2.6), `GOV-CTL-09` (ISO-IEC-42001 A.6.2.7-A.6.2.8), `GOV-CTL-11` (ISO-IEC-42001 A.8.2-A.8.5), `GOV-CTL-12` (ISO-IEC-42001 A.9.2-A.9.4), `GOV-CTL-14` (ISO-IEC-42001 Clause 9.1 & Clause 10.2), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-20` (EU-AI-ACT Art. 72 & Art. 73), `GOV-CTL-21` (NIST-AI-RMF GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5), `GOV-CTL-23` (MITRE-ATLAS AML.T0080, AML.T0082, AML.T0098, AML.T0101), `GOV-CTL-24` (RE-BASELINE V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839))

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `INCIDENT-ARCHIVE` | `pod-asset` | `schemas/incident-archive.schema.json` | none | a human closes the incident |
| `SERIOUS-INCIDENT-NOTICE` | `pod-asset` | `schemas/serious-incident-notice.schema.json` | `INCIDENT-ARCHIVE` | a human files the notice |
| `CONTINUATION-RECEIPT-LEDGER` | `lifecycle-log` | `schemas/continuation-receipt.schema.json` | none | none: an append-only record |
| `STATEMENT-OF-APPLICABILITY` | `pod-asset` | `schemas/statement-of-applicability.schema.json` | none | preparer, a distinct approver and the external lead auditor |
| `AUDITOR-EVIDENCE-PACK` | `pod-asset` | `schemas/auditor-evidence-pack.schema.json` | `AIBOM`, `CONTINUATION-RECEIPT-LEDGER`, `EGRESS-PROVENANCE-LOG`, `INCIDENT-ARCHIVE`, `PARITY-CERTIFICATE`, `QUORUM-LEDGER`, `STATEMENT-OF-APPLICABILITY`, `TASK-SUFFICIENCY-DOSSIER` | an external auditor verifies; a distinct human seals |

## Operational Procedure

1. On GOV00 TRIGGER_INCIDENT or confirmed harm, open a W5 incident frame: contain offending domains, export K-line bundles into INCIDENT-ARCHIVE, and draft SERIOUS-INCIDENT-NOTICE via aigov-incident-responder (GOV12) with explicit statutory deadline basis.
2. Obtain distinct human approval to file the external notice and close the incident frame; flag OVERDUE if the clock expires before approval.
3. On release or audit request (req_audit_pack_seal=1), verify gate_5of5_parity=1, gate_aibom_pinned=1 and comp_iso42005_signed=1.
4. Dispatch aigov-control-crosswalk-assembler (GOV13) to assemble STATEMENT-OF-APPLICABILITY and AUDITOR-EVIDENCE-PACK linking all seven pinned receipts (dossier, AIBOM, CONTINUATION-RECEIPT-LEDGER, QUORUM-LEDGER, PARITY-CERTIFICATE, EGRESS-PROVENANCE-LOG, INCIDENT-ARCHIVE) under {podBase}/audit/audit-pack-{epochId}.jsonld (GOV-SD-26).
5. Render canonical diff (GOV11), satisfy dwell and seal with distinct human sign-off; external ISO/IEC 42006 auditors verify signatures, SHACL shapes and 5-of-5 replay independently.

## Failure, Staleness & Recovery Guardrails

Never fabricate missing receipts or placeholder signatures: missing_receipts=1 escapes GOV13 to REWORK. Evidence pack sealing proves internal evidence integrity, never external ISO/IEC 42001 certification.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
