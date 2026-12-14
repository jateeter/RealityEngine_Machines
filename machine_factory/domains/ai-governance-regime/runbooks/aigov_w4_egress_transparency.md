# aigov_w4_egress_transparency: Egress Transparency & Anti-Bias Review Stewardship (W4)

- **Workflow:** `W4` — Egress transparency
- **Accountable role:** AIGOV::Egress & Transparency Lead
- **Independent reviewer:** AIGOV::Distinct Release Approver (`approver != preparer`, T15)
- **Runbook URN:** `urn:re:aigov:runbook:w4-egress-transparency:v1`
- **Frame contract:** one frame per outbound external message; GOV11 as the review step of every approving workflow
- **Opened by:** an outbound message (req_egress)
- **Governs:** the A2A/MCP boundary
- **Gate:** an unmarked external message is held

## Mission

Enforce EU AI Act Art. 50 machine-readable AI provenance on outbound external A2A/MCP messages (GOV10) and canonical diff rendering with dwell on every human approval step (GOV11).

## Scope: Machines, Agents and Controls

- **Machines (2):** `GOV10_synthetic-transparency-gate`, `GOV11_human-review-anti-bias-gate`
- **Agents (2):** `aigov-egress-provenance-tagger`, `aigov-diff-renderer`
- **Pinned controls (6):** `GOV-CTL-02` (ISO-IEC-42001 A.3.2-A.3.3), `GOV-CTL-08` (ISO-IEC-42001 A.6.2.6), `GOV-CTL-11` (ISO-IEC-42001 A.8.2-A.8.5), `GOV-CTL-17` (EU-AI-ACT Art. 12, Art. 14, Art. 26(2) & Art. 26(6)), `GOV-CTL-19` (EU-AI-ACT Art. 13 & Art. 50), `GOV-CTL-22` (OWASP-AGENTIC ASI01, ASI02, ASI06, ASI07, ASI08, ASI09, ASI10 & ACS v0.1.5)

## Accountable Governed Assets

| Asset Type | Storage | Schema | Upstream Dependencies | Approval |
|---|---|---|---|---|
| `EGRESS-PROVENANCE-LOG` | `lifecycle-log` | `schemas/egress-log.schema.json` | none | release of a held message by a human |

## Operational Procedure

1. On req_egress=1 at the A2A/MCP boundary, evaluate GOV10: internal messages (egress_external_comm=0) or already marked external messages (egress_art50_marked=1) permit release.
2. For unmarked external messages, hold outbound delivery and dispatch aigov-egress-provenance-tagger to attach machine-readable Art. 50 provenance or keep the message held for human disposition.
3. Record every GOV10 decision asynchronously in EGRESS-PROVENANCE-LOG via localAssetStorageStack POST /egress (GOV-SD-28, off the release critical path).
4. For every approving workflow (W1, W2, W5, W6), run GOV11 deterministic diff renderer (aigov-diff-renderer) and verify lane_diff_rendered=1 through dwell before accepting human approval.

## Failure, Staleness & Recovery Guardrails

If provenance tagging fails, GOV10 holds the outbound message fail-closed (HALT_PROMOTION/REWORK). If the lifecycle POST /egress write fails after release, flag the gap per GOV-SD-28 until engine-side WAL (GOV-R26) closes the durability window.

## Autonomy & T15 Boundary

Agents prepare drafts, analyses and frame returns under task-scoped EdDSA capabilities only; no agent approves, resumes an approval continuation, or self-signs (T15, GOV-R27).
