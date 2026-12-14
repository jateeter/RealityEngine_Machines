# aigov_w1_domain_admission: Domain Admission Stewardship (W1)

- **Workflow:** `W1` — Domain admission
- **Accountable role:** AIGOV::Domain Admission Lead
- **Independent reviewer:** AIGOV::Independent Risk & Legal Reviewer (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w1-domain-admission:v1`
- **Frame contract:** one frame per domain admission or renewal
- **Opened by:** an admission request (req_domain_admit) or a W7 renewal
- **Governs:** scripts/approve-domain.sh prepare / finalize
- **Gate:** approve-domain.sh admits only on the frame's closed, approved state

## Mission

Coordinate task-sufficiency analysis, ISO/IEC 42005 impact assessment, EU AI Act Art. 27 FRIA, high-risk bias audit and AIBOM pinning for every candidate domain entering scripts/approve-domain.sh.

## Scope: Machines, Agents and Controls

- **Machines (5):** `GOV01_impact-dossier-lifecycle`, `GOV02_task-sufficiency-gate`, `GOV03_socio-technical-bias-audit`, `GOV05_aibom-provenance-pin`, `GOV11_human-review-anti-bias-gate`
- **Agents (5):** `aigov-hazard-sufficiency-analyst`, `aigov-bias-audit-preparer`, `aigov-aibom-assembler`, `aigov-dossier-preparer`, `aigov-diff-renderer`
- **Pinned controls (16):** `GOV-CTL-01` (ISO-IEC-42001 A.2.2-A.2.4), `GOV-CTL-02` (ISO-IEC-42001 A.3.2-A.3.3), `GOV-CTL-03` (ISO-IEC-42001 A.4.2-A.4.6), `GOV-CTL-04` (ISO-IEC-42001 A.5.2-A.5.5), `GOV-CTL-05` (ISO-IEC-42005 ISO-42005:2025 Cl. 5-7), `GOV-CTL-07` (ISO-IEC-42001 A.6.2.2-A.6.2.5), `GOV-CTL-08` (ISO-IEC-42001 A.6.2.6), `GOV-CTL-10` (ISO-IEC-42001 A.7.2-A.7.5), `GOV-CTL-13` (ISO-IEC-42001 A.10.2-A.10.3), `GOV-CTL-15` (EU-AI-ACT Art. 9 & Art. 27), `GOV-CTL-16` (EU-AI-ACT Art. 10, Art. 11, Art. 53 & Annex IV), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-21` (NIST-AI-RMF GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5), `GOV-CTL-23` (MITRE-ATLAS AML.T0080, AML.T0082, AML.T0098, AML.T0101), `GOV-CTL-24` (RE-BASELINE V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839))

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `TASK-SUFFICIENCY-ANALYSIS` | `pod-asset` | `schemas/task-sufficiency-analysis.schema.json` | none | distinct-human sign-off (T15) |
| `IMPACT-ASSESSMENT` | `pod-asset` | `schemas/impact-assessment.schema.json` | none | distinct-human approval (T15) |
| `FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT` | `pod-asset` | `schemas/fundamental-rights-impact-assessment.schema.json` | none | distinct-human approval (T15) |
| `BIAS-AUDIT` | `pod-asset` | `schemas/bias-audit.schema.json` | none | auditor sign-off |
| `TASK-SUFFICIENCY-DOSSIER` | `pod-asset` | `schemas/task-sufficiency-dossier.schema.json` | `BIAS-AUDIT`, `FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT`, `IMPACT-ASSESSMENT`, `TASK-SUFFICIENCY-ANALYSIS` | distinct-human approval (T15); recertification lease (W7) |
| `AIBOM` | `pod-asset` | `schemas/aibom-manifest.schema.json` | none | none: the AIBOM verifier decides (gate_aibom_pinned) |

## Operational Procedure

1. Open a W1 admission frame triggered by req_domain_admit (or W7 renewal).
2. Run GOV02 (aigov-hazard-sufficiency-analyst) to verify every declared hazard is fiber-saturated or exposure-bounded (Proposition 1); halt on hazard_gaps.
3. Run GOV03 (aigov-bias-audit-preparer) for high-risk domains (comp_high_risk_domain=1); non-high-risk domains pass as exempt.
4. Run GOV05 (aigov-aibom-assembler) to pin foundation model digests, quantizations, optional tap/SAE dictionaries and all five voting runtimes.
5. Run GOV01 (aigov-dossier-preparer) to assemble the impact assessment, Art. 27 FRIA and signed dossier; leave unsupported sections explicitly unresolved.
6. Run GOV11 (aigov-diff-renderer) so a distinct human reviewer inspects the canonical diff and satisfies dwell (DWELL=2 steps) before resuming the approval continuation (T15).
7. Reject immediately on lane_re_pinned (T16), lane_stale, blind approval or unresolved required sections.

## Failure, Staleness & Recovery Guardrails

If any upstream document is re-pinned (T16) or the frame goes stale, GOV01 escapes to rework and downstream assets become STALE; open a revised frame revision rather than overriding an expired continuation.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
