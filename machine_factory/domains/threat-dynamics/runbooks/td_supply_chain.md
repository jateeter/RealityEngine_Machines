# Skill Supply-Chain Threat Observation (NISTAML.064) Runbook

- **Family ID:** `td_supply_chain`
- **Machine Family:** `supply-chain`
- **Runbook URN:** `urn:re:threat:runbook:supply-chain:v1`
- **Accountable Owner:** THREAT::Supply-Chain Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe unreviewed, persistent and credential-accessing agent skills (THR04 / NISTAML.064) without mutating skill registries or revoking credentials inside this domain.

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR04_malicious-skill-detector` | `THR04` | `NISTAML.064` | `[19984:19987]` | `[20120:20127]` | TD-CTL-04 |

## Operational Procedure

1. Confirm skill-registry verifier, trace observer and credential-store audit Sources feed cells [19984:19987].
2. On THREAT_SUSPECTED (unreviewed skill or isolated credential read), log the active skill provenance digest and stage.
3. On THREAT_CONFIRMED (unreviewed skill script execution followed by credential access, TD-SA-03), publish to THR00 and escalate to ai-governance-regime W4.

## Escalation and Boundary

Observe only (TD-SD-02). Skill quarantine and credential rotation are performed outside threat-dynamics by ai-governance-regime and infrastructure operators.
