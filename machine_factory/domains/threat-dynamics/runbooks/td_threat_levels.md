# Fleet Threat-Level Roll-Up Observation Runbook

- **Family ID:** `td_threat_levels`
- **Machine Family:** `threat-levels`
- **Runbook URN:** `urn:re:threat:runbook:threat-levels:v1`
- **Accountable Owner:** THREAT::Fleet Threat Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Fold CLEAR / THREAT_SUSPECTED / THREAT_CONFIRMED from all nine live observers (THR01-07, THR09, THR10) into a single worst-wins fleet observation (THR00) via the threat-dynamics.levels PE-composed bus.

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR00_threat-level-rollup` | `THR00` | `roll-up` | `[20176:20202]` | `[20203:20205]` | TD-CTL-11 |

## Operational Procedure

1. Confirm PE bus composition for threat-dynamics.levels maps THR01-07, THR09 and THR10 outputs onto THR00 input region [20176:20202].
2. Verify worst-wins precedence: THREAT_CONFIRMED outranks THREAT_SUSPECTED, and ALL_CLEAR asserts only when all 9 live observers report CLEAR.
3. Surface THR00 output [20203:20205] on dashboards and governance triage queues without triggering automatic enforcement inside threat-dynamics.

## Escalation and Boundary

Observe only (TD-SD-02). THR00 is an observational roll-up bridge; enforcement decisions occur only in ai-governance-regime.
