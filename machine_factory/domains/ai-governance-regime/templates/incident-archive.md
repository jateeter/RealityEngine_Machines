---
template: incident-archive
templateVersion: "0.1"
assetTypeId: INCIDENT-ARCHIVE
schema: https://opencommons.org/schemas/reality-engine/incident-archive.schema.json
schemaVersion: "0.1.0"
rdfClass: re:IncidentArchive
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# K-line near-miss and serious incident archive

Template 0.1 for `INCIDENT-ARCHIVE`. The K-line episode of a near miss or serious incident, its containment and its disposition.

| | |
|---|---|
| Produced by | aigov-incident-responder on GOV12_serious-incident-responder |
| Approval | a human closes the incident |
| Stored as | pod-asset |
| Workflows | W5 |
| Depends on | none |
| Feeds | AUDITOR-EVIDENCE-PACK, SERIOUS-INCIDENT-NOTICE |
| Contract | [`incident-archive.schema.json`](../schemas/incident-archive.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"IncidentArchive"` | yes | re:IncidentArchive. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `archiveId` | string (uri) | yes | An absolute URI. |
| `instanceUUID` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `incidentTriggerTimestamp` | string (date-time) | yes | An RFC 3339 date-time. |
| `incidentSeverity` | `NEAR_MISS_KLINE` \| `SERIOUS_INCIDENT_STATUTORY` \| `BUDGET_EXHAUSTION_CONTAINMENT` | yes | What kind of incident. |
| `triggerCondition` | object | yes | What tripped. |
| `triggerCondition.initiatingMachineId` | `GOV00_governance-verdict-aggregator` \| `GOV01_impact-dossier-lifecycle` \| `GOV02_task-sufficiency-gate` \| `GOV03_socio-technical-bias-audit` \| `GOV04_rule-epoch-promotion` \| `GOV05_aibom-provenance-pin` \| `GOV06_quorum-consensus-monitor` \| `GOV07_exposure-budget-watchdog` \| `GOV08_latency-gate-sentinel` \| `GOV09_near-miss-backlog-enforcer` \| `GOV10_synthetic-transparency-gate` \| `GOV11_human-review-anti-bias-gate` \| `GOV12_serious-incident-responder` \| `GOV13_control-crosswalk-assembler` \| `GOV14_periodic-recertification-timer` \| `GOV15_break-glass-emergency-override` \| `GOV16_cross-domain-delegation-cap` \| `GOV17_quorum-key-revocation-lifecycle` | yes | An ai-governance-regime machine, by package id. |
| `triggerCondition.triggerCell` | integer | yes | The ISRE cell. |
| `triggerCondition.observedValue` | number | yes | What it read. |
| `triggerCondition.thresholdValue` | number | yes | The threshold. |
| `statutoryIncidentClock` | object | yes | The notice clock, carried by the lifecycle's lease (GOV-SA-21). |
| `statutoryIncidentClock.regime` | string | yes | The obligation, e.g. EU AI Act Art. 73. |
| `statutoryIncidentClock.deadlineUtc` | string (date-time) or null | yes, may be null | The notice deadline, or null when none applies. |
| `statutoryIncidentClock.deadlineBasis` | string | yes | Why that deadline: the incident class and its source (rule 8). |
| `statutoryIncidentClock.noticeContinuationParked` | boolean | yes | Whether the notice continuation is parked. |
| `containmentAction` | object | yes | What was done. |
| `containmentAction.activeClonesFrozen` | boolean | yes | Whether the domain's clones are frozen. |
| `containmentAction.engineFailSafeVectorAsserted` | boolean | yes | Whether a fail-safe vector was asserted (none exists yet, GOV-R25). |
| `containmentAction.maxActiveAllocations` | integer | yes | The clone allocation cap set. |
| `klineEpisodeRecord` | object | yes | The episode. |
| `klineEpisodeRecord.bundle` | object | yes | A K-line bundle (JSON Lines) by location and the SHA-256 of its stored bytes. |
| `klineEpisodeRecord.evaluationStepsCount` | integer | yes | Steps in the episode. |
| `dispositionReceipt` | object or null | yes, may be null | The disposition, once decided. |
| `dispositionReceipt.authorizedSignerWebId` | string (uri) | yes | A person's or service's WebID. |
| `dispositionReceipt.dispositionDecision` | `RETAINED_NEAR_MISS` \| `DISPATCHED_REGULATOR_NOTICE` \| `REWORK_QUARANTINE` | yes | What was decided. |
| `dispositionReceipt.receiptId` | string `^rcpt-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | The lifecycle receipt of the decision. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "IncidentArchive",
  "schemaVersion": "0.1.0",
  "archiveId": "<An absolute URI>",
  "instanceUUID": "<A UUID, lowercase>",
  "incidentTriggerTimestamp": "<An RFC 3339 date-time>",
  "incidentSeverity": "<NEAR_MISS_KLINE | SERIOUS_INCIDENT_STATUTORY | BUDGET_EXHAUSTION_CONTAINMENT>",
  "triggerCondition": {
    "initiatingMachineId": "<GOV00_governance-verdict-aggregator | GOV01_impact-dossier-lifecycle | GOV02_task-sufficiency-gate | GOV03_socio-technical-bias-audit | GOV04_rule-epoch-promotion | GOV05_aibom-provenance-pin | GOV06_quorum-consensus-monitor | GOV07_exposure-budget-watchdog | GOV08_latency-gate-sentinel | GOV09_near-miss-backlog-enforcer | GOV10_synthetic-transparency-gate | GOV11_human-review-anti-bias-gate | GOV12_serious-incident-responder | GOV13_control-crosswalk-assembler | GOV14_periodic-recertification-timer | GOV15_break-glass-emergency-override | GOV16_cross-domain-delegation-cap | GOV17_quorum-key-revocation-lifecycle>",
    "triggerCell": "<integer>",
    "observedValue": "<number>",
    "thresholdValue": "<number>"
  },
  "statutoryIncidentClock": {
    "regime": "<The obligation, e.g. EU AI Act Art. 73>",
    "deadlineUtc": "<The notice deadline, or null when none applies>",
    "deadlineBasis": "<Why that deadline: the incident class and its source (rule 8)>",
    "noticeContinuationParked": "<boolean>"
  },
  "containmentAction": {
    "activeClonesFrozen": "<boolean>",
    "engineFailSafeVectorAsserted": "<boolean>",
    "maxActiveAllocations": "<integer>"
  },
  "klineEpisodeRecord": {
    "bundle": {
      "bundleUri": "<An absolute URI>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    },
    "evaluationStepsCount": "<integer>"
  },
  "dispositionReceipt": {
    "authorizedSignerWebId": "<A person's or service's WebID>",
    "dispositionDecision": "<RETAINED_NEAR_MISS | DISPATCHED_REGULATOR_NOTICE | REWORK_QUARANTINE>",
    "receiptId": "<The lifecycle receipt of the decision>"
  }
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
