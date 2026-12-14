# aigov_w3_runtime_assurance: Runtime Assurance & Watchdog Stewardship (W3)

- **Workflow:** `W3` — Runtime assurance
- **Accountable role:** AIGOV::Runtime Safety Operations Lead
- **Independent reviewer:** AIGOV::Distinct Incident Containment Operator (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w3-runtime-assurance:v1`
- **Frame contract:** one frame per breach or backlog episode, opened when a watchdog fixture (GOV07, GOV08, GOV09, GOV16) dispatches (GOV-SD-31)
- **Opened by:** the fixtures' Sources
- **Governs:** the live engines' exposure budget, latency and delegation
- **Gate:** GOV00 halts or revokes; agents advise, the delegation clamp acts after approval

## Mission

Operate continuous runtime watchdogs for conserved exposure budgets (GOV07), latency drift (GOV08), near-miss K-line backlogs (GOV09), cross-domain delegation caps (GOV16) and domain verdict folding (GOV00).

## Scope: Machines, Agents and Controls

- **Machines (5):** `GOV00_governance-verdict-aggregator`, `GOV07_exposure-budget-watchdog`, `GOV08_latency-gate-sentinel`, `GOV09_near-miss-backlog-enforcer`, `GOV16_cross-domain-delegation-cap`
- **Agents (3):** `aigov-incident-triage`, `aigov-near-miss-triage`, `aigov-delegation-clamp`
- **Pinned controls (10):** `GOV-CTL-07` (ISO-IEC-42001 A.6.2.2-A.6.2.5), `GOV-CTL-12` (ISO-IEC-42001 A.9.2-A.9.4), `GOV-CTL-13` (ISO-IEC-42001 A.10.2-A.10.3), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-18` (EU-AI-ACT Art. 15(1)-(4) & Art. 17), `GOV-CTL-20` (EU-AI-ACT Art. 72 & Art. 73), `GOV-CTL-21` (NIST-AI-RMF GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5), `GOV-CTL-23` (MITRE-ATLAS AML.T0080, AML.T0082, AML.T0098, AML.T0101), `GOV-CTL-24` (RE-BASELINE V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839))

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `INCIDENT-TRIAGE-SUMMARY` | `frame-return` | `schemas/incident-triage-summary.schema.json` | none | operator decides containment |
| `NEAR-MISS-CLASSIFICATION` | `frame-return` | `schemas/near-miss-classification.schema.json` | none | review of candidate rules happens in W2 |

## Operational Procedure

1. Monitor continuous Sources through the shared extension corpus (including threat-dynamics published lanes mon_canary_drift_score and mon_xdomain_mu_agg).
2. On approach-band or sustained breach (debounce=3 steps for GOV07/GOV08/GOV16, 2 steps for GOV09), open a W3 episode frame (GOV-SD-31).
3. Dispatch aigov-incident-triage (GOV07/GOV16) to write INCIDENT-TRIAGE-SUMMARY into the frame return and report confirmed_harm (advise-only, no pod.write).
4. Dispatch aigov-near-miss-triage (GOV09) to classify near-miss K-lines into NEAR-MISS-CLASSIFICATION and optionally draft a provisional CANDIDATE-RULE-SET for W2.
5. On GOV16 approach/breach, dispatch aigov-delegation-clamp (supervised-act) to clamp A2A delegation depth after operator approval.
6. Hold SR latches (GOV07, GOV09, GOV16) as closed automaton state (GOV-SA-24) until all release conditions are satisfied AND a distinct operator approves release.
7. Aggregate fixture verdicts through GOV00 (HALT_PROMOTION and REVOKE_EPOCH veto any PERMIT_DEPLOY; TRIGGER_INCIDENT opens W5).

## Failure, Staleness & Recovery Guardrails

Latched watchdogs never auto-clear on a single nominal sample. Confirmed in-bounds harm (mon_t13_incident_cnt > 0) escalates directly to W5 (GOV12) for containment, fail-safe vector enforcement (s_safe) and statutory notice drafting.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
