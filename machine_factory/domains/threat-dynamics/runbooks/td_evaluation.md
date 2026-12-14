# Red-Team Evaluation Gate Observation (SP 2400-102 5.1.3, Gap 3) Runbook

- **Family ID:** `td_evaluation`
- **Machine Family:** `evaluation`
- **Runbook URN:** `urn:re:threat:runbook:evaluation:v1`
- **Accountable Owner:** THREAT::Red-Team Evaluation Observer
- **Escalation Reviewer:** AIGOV::Domain Admission & Promotion Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe candidate red-team suite completion, NISTAML.061-.067 class coverage, attack success rate (<= 0.05) and V0.18 T13 status (THR08), publishing GATE_PASS (cell 20158) for GOV01 via the lifecycle frame-fact writer (GOV-R19, TD-R07).

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR08_red-team-result-gate` | `THR08` | `TD-GATE-REDTEAM` | `[20048:20051]` | `[20152:20159]` | TD-CTL-08 |

## Published Lanes to `ai-governance-regime`

| Signal | Gap | Delivery | Governance Consumer(s) |
|---|---|---|---|
| `gate_redteam_pass` | 3 | THR08's GATE_PASS, carried into the GOV01 clone as a frame fact by the asset lifecycle (GOV-R19) | `GOV01_impact-dossier-lifecycle` cell `19470` |

## Operational Procedure

1. Confirm red-team harness Sources feed THR08 cells [20048:20051].
2. Verify incomplete runs (rt_suite_completed=0) assert neither GATE_PASS nor GATE_FAIL so gate_redteam_pass stays 0 (TD-SA-05).
3. Verify GATE_PASS (cell 20158) asserts iff completed=1, ASR<=0.05, unmitigated_t13=0 and class_coverage=1; relay into GOV01 clone cell 19470 via localAssetStorageStack lifecycle frame-fact writer (GOV-R19).
4. Note THR08 is a pre-deployment evaluation gate and is intentionally excluded from THR00's live threat-level roll-up.

## Escalation and Boundary

Observe only (TD-SD-02). THR08 emits GATE_PASS / GATE_FAIL; GOV01 (ai-governance-regime W1) consumes gate_redteam_pass and makes the admission decision.
