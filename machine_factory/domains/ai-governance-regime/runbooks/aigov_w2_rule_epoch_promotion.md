# aigov_w2_rule_epoch_promotion: Rule-Epoch Promotion Stewardship (W2)

- **Workflow:** `W2` — Rule-epoch promotion
- **Accountable role:** AIGOV::Rule Epoch Promotion Lead
- **Independent reviewer:** AIGOV::Multi-Unit Approval Quorum (Risk, Engineering, Legal) (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w2-rule-epoch-promotion:v1`
- **Frame contract:** one frame per rule epoch
- **Opened by:** an epoch-swap request (req_epoch_swap), a W3 near-miss rule draft, or a W6 ratification
- **Governs:** scripts/approve-domain.sh deploy / domains/deployments
- **Gate:** a deployment proceeds only on the frame's promoted state and GOV06's quorum verdict

## Mission

Gate every rule-epoch swap (scripts/approve-domain.sh deploy) on sandbox near-miss replay, 5-of-5 voter parity, proven-rule-set memorialization (GOV-SD-32), pinned AIBOM and diverse human approval quorum dwell.

## Scope: Machines, Agents and Controls

- **Machines (4):** `GOV04_rule-epoch-promotion`, `GOV05_aibom-provenance-pin`, `GOV06_quorum-consensus-monitor`, `GOV11_human-review-anti-bias-gate`
- **Agents (5):** `aigov-replay-analyst`, `aigov-aibom-assembler`, `aigov-quorum-bundle-assembler`, `aigov-near-miss-triage`, `aigov-diff-renderer`
- **Pinned controls (14):** `GOV-CTL-01` (ISO-IEC-42001 A.2.2-A.2.4), `GOV-CTL-02` (ISO-IEC-42001 A.3.2-A.3.3), `GOV-CTL-03` (ISO-IEC-42001 A.4.2-A.4.6), `GOV-CTL-06` (ISO-IEC-42001 A.6.1.2-A.6.1.3), `GOV-CTL-07` (ISO-IEC-42001 A.6.2.2-A.6.2.5), `GOV-CTL-08` (ISO-IEC-42001 A.6.2.6), `GOV-CTL-10` (ISO-IEC-42001 A.7.2-A.7.5), `GOV-CTL-13` (ISO-IEC-42001 A.10.2-A.10.3), `GOV-CTL-16` (EU-AI-ACT Art. 10, Art. 11, Art. 53 & Annex IV), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-18` (EU-AI-ACT Art. 15(1)-(4) & Art. 17), `GOV-CTL-21` (NIST-AI-RMF GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5), `GOV-CTL-24` (RE-BASELINE V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839))

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `CANDIDATE-RULE-SET` | `frame-return` | `schemas/candidate-rule-set.schema.json` | none | none: provisional until the replay passes and parity holds (GOV-SD-32) |
| `REPLAY-REPORT` | `frame-return` | `schemas/replay-report.schema.json` | `CANDIDATE-RULE-SET` | none: the machine decides (replay-pass, replay-fail) |
| `PARITY-CERTIFICATE` | `external` | `schemas/kperf-parity-cert.schema.json` | `CANDIDATE-RULE-SET` | none: a regression record |
| `PROVEN-RULE-SET` | `pod-asset` | `schemas/proven-rule-set.schema.json` | `CANDIDATE-RULE-SET`, `PARITY-CERTIFICATE`, `REPLAY-REPORT` | the W2 approval quorum signs it (QUORUM-LEDGER) |
| `QUORUM-LEDGER` | `pod-asset` | `schemas/quorum-ledger.schema.json` | `AIBOM`, `PARITY-CERTIFICATE`, `PROVEN-RULE-SET`, `QUORUM-KEYRING`, `REPLAY-REPORT` | q-of-n signers by org unit (approval quorum, GOV-SD-13) |

## Operational Procedure

1. Open a W2 rule-epoch frame holding the provisional CANDIDATE-RULE-SET in the frame return (never in the POD, GOV-SD-32).
2. Dispatch aigov-replay-analyst (GOV04) to replay candidate rules over near-miss K-lines in a sandbox universe and record REPLAY-REPORT.
3. Verify PARITY-CERTIFICATE establishes 5-of-5-unanimous agreement (C++, LSP, Scala, Rust, Go; CI#839) and sets gate_5of5_parity=1.
4. Only after REPLAY_PASS and PARITY_MAINTAINED, dispatch aigov-near-miss-triage (pod.write scoped to proven sets, GOV-SD-32) to memorialize PROVEN-RULE-SET in the POD; proven-same-bytes SHACL rule enforces byte identity.
5. Verify GOV05 pins the epoch AIBOM (gate_aibom_pinned=1).
6. Dispatch aigov-quorum-bundle-assembler (GOV06) to canonicalize the bundle pointing at PROVEN-RULE-SET and collect distinct Risk, Engineering and Legal signatures (no preparer among signers, GOV-SA-18).
7. Park GOV04 in S2_AwaitingQuorum through dwell (DWELL=2 steps) with rendered diff (GOV11) before permitting promotion; halt immediately on re-pin, staleness, parity loss or self-signer violation.

## Failure, Staleness & Recovery Guardrails

Meta-governance runs at zero exposure budget (mu=0). If signers are unreachable during a genuine emergency, never bypass GOV04; invoke W6 break-glass (GOV15) which queues mandatory post-hoc W2 ratification within the 4-hour lease.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
