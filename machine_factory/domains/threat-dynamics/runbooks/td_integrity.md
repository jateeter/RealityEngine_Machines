# Agent Integrity Threat Observation (NISTAML.061-.063) Runbook

- **Family ID:** `td_integrity`
- **Machine Family:** `integrity`
- **Runbook URN:** `urn:re:threat:runbook:integrity:v1`
- **Accountable Owner:** THREAT::Integrity Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe agent hijacking (THR01 / NISTAML.061), memory poisoning (THR02 / NISTAML.062) and malicious tool / rogue MCP behavior (THR03 / NISTAML.063) across planning, execution and observation stages.

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR01_agent-hijacking-detector` | `THR01` | `NISTAML.061` | `[19936:19938]` | `[20096:20103]` | TD-CTL-01 |
| `THR02_memory-poisoning-detector` | `THR02` | `NISTAML.062` | `[19952:19954]` | `[20104:20111]` | TD-CTL-02 |
| `THR03_malicious-tool-detector` | `THR03` | `NISTAML.063` | `[19968:19972]` | `[20112:20119]` | TD-CTL-03 |

## Operational Procedure

1. Confirm simulated or staged A2A trace, memory provenance and MCP tool-registry Sources are feeding cells [19936:19972].
2. On THREAT_SUSPECTED (AMBER), record the SP 2400-102 4.1.1 stage bit (STAGE_PLANNING / STAGE_EXECUTION / STAGE_OBSERVATION) and correlate with active A2A episode traces.
3. On THREAT_CONFIRMED (RED), publish to threat-dynamics.levels (THR00) and notify ai-governance-regime incident responders (W4); never halt, revoke or latch inside threat-dynamics (TD-SD-02).
4. Remember output persistence (TD-SD-08): latched outputs reflect the last asserted observation until a subsequent CES matches.

## Escalation and Boundary

Observe only (TD-SD-02). No agent is dispatched by threat-dynamics. Containment, revocation and incident latching are executed solely by ai-governance-regime W3/W4 after reviewing published observations.
