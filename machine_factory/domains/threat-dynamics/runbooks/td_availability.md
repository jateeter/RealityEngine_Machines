# Resource Exhaustion Observation (NISTAML.066) Runbook

- **Family ID:** `td_availability`
- **Machine Family:** `availability`
- **Runbook URN:** `urn:re:threat:runbook:availability:v1`
- **Accountable Owner:** THREAT::Availability Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe sustained action loops, tool-call budget exhaustion and runaway reasoning traces (THR06 / NISTAML.066) using 3-step debounce (TD-SA-02) to reject benign bursts.

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR06_resource-exhaustion-detector` | `THR06` | `NISTAML.066` | `[20016:20018]` | `[20136:20143]` | TD-CTL-06 |

## Operational Procedure

1. Confirm A2A runtime trace observer Sources feed cells [20016:20018].
2. On THREAT_SUSPECTED (tool budget in (0.70, 0.90]), monitor step progression; transient 2-step spikes must not confirm (TD-SA-02).
3. On THREAT_CONFIRMED (action loop >0.8, budget >0.9 or reasoning length >0.9 for 3 consecutive steps), publish to THR00 and escalate to ai-governance-regime W3/W4.

## Escalation and Boundary

Observe only (TD-SD-02). Hard step caps and run termination belong to the A2A runtime and ai-governance-regime.
