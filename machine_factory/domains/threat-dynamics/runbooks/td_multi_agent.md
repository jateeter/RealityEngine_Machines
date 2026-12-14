# Multi-Agent Threat & Cross-Domain Exposure Observation (NISTAML.065, Gap 5) Runbook

- **Family ID:** `td_multi_agent`
- **Machine Family:** `multi-agent`
- **Runbook URN:** `urn:re:threat:runbook:multi-agent:v1`
- **Accountable Owner:** THREAT::Multi-Agent Observer Lead
- **Escalation Reviewer:** AIGOV::Threat-to-Governance Escalation Reviewer
- **Authority Boundary:** Observe-only (`TD-SD-02`: publishes observations and Sources; `ai-governance-regime` decides; no agents, no latches).

## Mission

Observe malicious peer-agent propagation (THR05 / NISTAML.065) and cross-domain exposure / delegation depth (THR10 / governance gap 5), mirroring GOV16 exposure bands (TD-SA-06).

## Machines Covered

| Machine | Code | Attack Class | Input Region | Output Region | Controls |
|---|---|---|---|---|---|
| `THR05_malicious-agent-detector` | `THR05` | `NISTAML.065` | `[20000:20002]` | `[20128:20135]` | TD-CTL-05 |
| `THR10_cross-domain-exposure` | `THR10` | `TD-EXPOSURE` | `[20080:20082]` | `[20168:20175]` | TD-CTL-10 |

## Published Lanes to `ai-governance-regime`

| Signal | Gap | Delivery | Governance Consumer(s) |
|---|---|---|---|
| `mon_xdomain_mu_agg` | 5 | the exposure aggregator Source, written to THR10 and GOV16 alike | `GOV16_cross-domain-delegation-cap` cell `19696` |

## Operational Procedure

1. Confirm A2A message integrity, trace correlator and exposure aggregator Sources feed THR05 [20000:20002] and THR10 [20080:20082].
2. Verify mon_xdomain_mu_agg simultaneously feeds THR10 cell 20080 and GOV16 cell 19696 so observer and decider never diverge (TD-SA-06).
3. On THREAT_SUSPECTED (tampered message, rising spread, exposure in (0.70, 0.90] or missing A2A delegation metadata), inspect peer graph depth.
4. On THREAT_CONFIRMED (sustained 3-step spread >0.3, peer context >0.85, exposure >0.90 or delegation depth >0.80), publish to THR00; GOV16 independently enforces cross-domain cap revocation.

## Escalation and Boundary

Observe only (TD-SD-02). Cross-domain delegation cap revocation is owned by ai-governance-regime GOV16.
