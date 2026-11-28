---
template: incident-triage-summary
templateVersion: "0.1"
assetTypeId: INCIDENT-TRIAGE-SUMMARY
schema: https://opencommons.org/schemas/reality-engine/incident-triage-summary.schema.json
schemaVersion: "0.1.0"
rdfClass: re:IncidentTriageSummary
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Breach triage summary and confirmed-harm finding

Template 0.1 for `INCIDENT-TRIAGE-SUMMARY`. The triage agent's summary of a breach, its proposed containment and whether harm is confirmed.

| | |
|---|---|
| Produced by | aigov-incident-triage on GOV07_exposure-budget-watchdog |
| Approval | operator decides containment |
| Stored as | frame-return (the return of the W3 episode frame (GOV-SD-31); the agent advises and holds no pod.write) |
| Workflows | W3 |
| Depends on | none |
| Feeds | none |
| Contract | [`incident-triage-summary.schema.json`](../schemas/incident-triage-summary.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"IncidentTriageSummary"` | yes | re:IncidentTriageSummary. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `sourceMachine` | `GOV07_exposure-budget-watchdog` \| `GOV16_cross-domain-delegation-cap` | yes | The watchdog that latched. |
| `breachSummary` | string | yes | What happened, from the K-lines. |
| `klineRefs` | list of object | yes | The K-lines read. |
| `proposedContainment` | string | yes | What the agent proposes; the operator decides. |
| `confirmedHarm` | boolean | yes | Whether harm is confirmed (feeds mon_t13_incident_cnt). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "IncidentTriageSummary",
  "schemaVersion": "0.1.0",
  "sourceMachine": "<GOV07_exposure-budget-watchdog | GOV16_cross-domain-delegation-cap>",
  "breachSummary": "<What happened, from the K-lines>",
  "klineRefs": [
    {
      "bundleUri": "<An absolute URI>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    }
  ],
  "proposedContainment": "<What the agent proposes; the operator decides>",
  "confirmedHarm": "<boolean>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
