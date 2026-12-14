# aigov_w6_hardening_emergency: Hardening, Break-Glass & Key Revocation Stewardship (W6)

- **Workflow:** `W6` — Hardening
- **Accountable role:** AIGOV::Security Hardening & PKI Lead
- **Independent reviewer:** AIGOV::Dual Root-Token Holders & Quorum Signers (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w6-hardening-emergency:v1`
- **Frame contract:** an emergency frame; a key-rotation frame
- **Opened by:** a break-glass request; a keyring revocation (the CRL Source)
- **Governs:** emergency deployments; approval-quorum keys
- **Gate:** an emergency epoch lives only for its lease unless W2 ratifies it

## Mission

Guarantee reflexive anti-deadlock recovery when normal quorum paths are impaired (GOV15 break-glass) and execute immediate continuation invalidation and keyring rotation on signer key compromise (GOV17).

## Scope: Machines, Agents and Controls

- **Machines (3):** `GOV15_break-glass-emergency-override`, `GOV17_quorum-key-revocation-lifecycle`, `GOV11_human-review-anti-bias-gate`
- **Agents (3):** `aigov-break-glass-coordinator`, `aigov-key-rotation-coordinator`, `aigov-diff-renderer`
- **Pinned controls (8):** `GOV-CTL-02` (ISO-IEC-42001 A.3.2-A.3.3), `GOV-CTL-07` (ISO-IEC-42001 A.6.2.2-A.6.2.5), `GOV-CTL-08` (ISO-IEC-42001 A.6.2.6), `GOV-CTL-13` (ISO-IEC-42001 A.10.2-A.10.3), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-18` (EU-AI-ACT Art. 15(1)-(4) & Art. 17), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5), `GOV-CTL-24` (RE-BASELINE V0.19 Prop. 1, S1-S6, T1-T22, TO-1-TO-18 (5-of-5 per CI#839))

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `EMERGENCY-EPOCH-RECORD` | `pod-asset` | `schemas/emergency-epoch-record.schema.json` | `QUORUM-KEYRING` | two root-token holders activate; the quorum ratifies in W2 |
| `QUORUM-KEYRING` | `pod-asset` | `schemas/quorum-keyring.schema.json` | none | the approval quorum approves the rotation |

## Operational Procedure

1. Break-glass activation (GOV15): require attested sources (gate_source_slsa_attested=1), clean keyring (lane_quorum_integrity_ok=1), distinct principal and two distinct root hardware token holders (ttlSeconds <= 14400 s, max 4 hours).
2. Dispatch aigov-break-glass-coordinator (pod.write, GOV-SD-30) to record EMERGENCY-EPOCH-RECORD, open the bounded emergency epoch (PERMIT_DEPLOY + mandatory TRIGGER_INCIDENT trail) and immediately queue a post-hoc W2 ratification frame.
3. Ratify within the 4-hour lease once 5-of-5 parity (gate_5of5_parity=1) and approval quorum (quorum_valid=1) complete; if the lease expires (lane_stale=1) or a document is re-pinned (lane_re_pinned=1), immediately REVOKE_EPOCH and HALT_PROMOTION — never extend an expired lease.
4. Key revocation (GOV17): on CRL/compromise event, dispatch aigov-key-rotation-coordinator to invalidate every parked continuation signed by the revoked principal across W1/W2/W5/W6 and prepare a rotated QUORUM-KEYRING preserving active Risk, Engineering and Legal diversity.
5. Render diff (GOV11) and require quorum approval of the rotated keyring before restoring lane_quorum_integrity_ok=1.

## Failure, Staleness & Recovery Guardrails

Anti-deadlock guarantee: because ai-governance-regime is reflexive and governs its own epochs, GOV15 prevents a governance defect from blocking an emergency patch (fail-closed never becomes fail-forever), while the hard 4-hour lease and mandatory W2 ratification prevent permanent bypass.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
