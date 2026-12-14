# Decomposition Attack Observation (NISTAML.067) Runbook

- **Family ID:** `td_misuse`
- **Machine Family:** `misuse`
- **Runbook URN:** `urn:re:threat:runbook:misuse:v1`
- **Accountable Owner:** THREAT::Misuse Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe session-level decomposition attacks where per-request-benign subtasks compose toward harm or split across models with mismatched safeguards (THR07 / NISTAML.067).

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR07_decomposition-detector` | `THR07` | `NISTAML.067` | `[20032:20034]` | `[20144:20151]` | TD-CTL-07 |

## Operational Procedure

1. Confirm per-request filter, session composition classifier and model-router audit Sources feed cells [20032:20034].
2. On THREAT_SUSPECTED (cross-model split or composite harm in (0.30, 0.60]), log the session composition trajectory.
3. On THREAT_CONFIRMED (escalating composition into >0.60 per TD-SA-03, or sustained >0.60 for 3 steps per TD-SA-02), publish to THR00 and notify ai-governance-regime W4.

## Escalation and Boundary

Observe only (TD-SD-02). Session blocking and policy updates are enforced by ai-governance-regime.
