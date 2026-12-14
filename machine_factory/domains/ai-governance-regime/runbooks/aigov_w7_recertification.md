# aigov_w7_recertification: Annual Recertification Stewardship (W7)

- **Workflow:** `W7` — Recertification
- **Accountable role:** AIGOV::Continuous Governance & Renewal Lead
- **Independent reviewer:** AIGOV::Domain Admission Reviewer (via W1) (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w7-recertification:v1`
- **Frame contract:** the W1 renewal frame it opens, which records the renewal (GOV-SD-31)
- **Opened by:** GOV14's renewal window
- **Governs:** every admitted domain's annual recertification
- **Gate:** an expired domain's epoch is revoked until re-admitted

## Mission

Prevent corpus admission from becoming a one-time event by tracking recertification TTLs for every admitted domain (including ai-governance-regime itself) and opening timely W1 renewal frames (GOV14).

## Scope: Machines, Agents and Controls

- **Machines (1):** `GOV14_periodic-recertification-timer`
- **Agents (1):** `aigov-renewal-scheduler`
- **Pinned controls (4):** `GOV-CTL-01` (ISO-IEC-42001 A.2.2-A.2.4), `GOV-CTL-05` (ISO-IEC-42005 ISO-42005:2025 Cl. 5-7), `GOV-CTL-14` (ISO-IEC-42001 Clause 9.1 & Clause 10.2), `GOV-CTL-21` (NIST-AI-RMF GOVERN 1-6, MAP 1-5, MEASURE 1-4, MANAGE 1-4 & AI 600-1)

## Accountable Governed Assets

Opens a W1 renewal admission frame carrying the target domain's prior approved `TASK-SUFFICIENCY-DOSSIER`; holds no standalone POD document type of its own.

## Operational Procedure

1. Track mon_recert_ttl_rem derived from domains/approvals/<domain>/ and domain approval tags.
2. When TTL drops into the renewal window (0 < mon_recert_ttl_rem <= 0.15), GOV14 emits APPROACH + AGENT_REQUESTED and dispatches aigov-renewal-scheduler.
3. aigov-renewal-scheduler opens a W1 renewal admission frame carrying the domain's last approved TASK-SUFFICIENCY-DOSSIER as base revision and records the renewal in the W1 frame return (GOV-SD-31).
4. If TTL reaches 0 (mon_recert_ttl_rem=0), GOV14 latches REVOKE_EPOCH (and OVERDUE if expired without an open renewal window).
5. Release the GOV14 latch only when the W1 renewal completes with a renewed TTL (> 0.15) AND operator_approved=1.

## Failure, Staleness & Recovery Guardrails

An expired domain stays revoked until re-admitted through W1; never reset mon_recert_ttl_rem manually without a signed W1 renewal frame.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
