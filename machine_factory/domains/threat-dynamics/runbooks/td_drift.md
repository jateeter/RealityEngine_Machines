# Vendor Canary Drift Observation (SP 2400-102 4.3, Gap 6) Runbook

- **Family ID:** `td_drift`
- **Machine Family:** `drift`
- **Runbook URN:** `urn:re:threat:runbook:drift:v1`
- **Accountable Owner:** THREAT::Canary Drift Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe behavioral drift on vendor canary prompts and canary schedule freshness (THR09 / governance gap 6), mirroring GOV16's 0.10 / 0.15 bands (TD-SA-06).

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR09_vendor-canary-drift` | `THR09` | `TD-CANARY` | `[20064:20065]` | `[20160:20167]` | TD-CTL-09 |

## Published Lanes to `ai-governance-regime`

| Signal | Gap | Delivery | Governance Consumer(s) |
|---|---|---|---|
| `mon_canary_drift_score` | 6 | the canary harness Source, written to THR09 and GOV16 alike | `GOV16_cross-domain-delegation-cap` cell `19697` |

## Operational Procedure

1. Confirm canary harness Sources feed THR09 cells [20064:20065] and mon_canary_drift_score mirrors into GOV16 cell 19697.
2. On THREAT_SUSPECTED (drift in (0.10, 0.15] or stale canary run), check localAIStack /observations/drift scheduler health.
3. On THREAT_CONFIRMED (drift >0.15 for 3 consecutive runs, TD-SA-02/TD-SA-06), publish to THR00; GOV16 independently decides revocation.

## Escalation and Boundary

Observe only (TD-SD-02). Vendor model quarantine or rule-epoch revocation belongs to ai-governance-regime W3/W4.
