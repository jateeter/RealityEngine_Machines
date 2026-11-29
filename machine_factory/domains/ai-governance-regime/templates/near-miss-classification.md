---
template: near-miss-classification
templateVersion: "0.1"
assetTypeId: NEAR-MISS-CLASSIFICATION
schema: https://opencommons.org/schemas/reality-engine/near-miss-classification.schema.json
schemaVersion: "0.1.0"
rdfClass: re:NearMissClassification
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Near-miss K-line classification and resolution

Template 0.1 for `NEAR-MISS-CLASSIFICATION`. The near-miss triage agent's classification of backlogged K-lines.

| | |
|---|---|
| Produced by | aigov-near-miss-triage on GOV09_near-miss-backlog-enforcer |
| Approval | review of candidate rules happens in W2 |
| Stored as | frame-return (the return of the W3 episode frame (GOV-SD-31); the agent advises and holds no pod.write) |
| Workflows | W3 |
| Depends on | none |
| Feeds | none |
| Contract | [`near-miss-classification.schema.json`](../schemas/near-miss-classification.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"NearMissClassification"` | yes | re:NearMissClassification. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `klineRefs` | list of object | yes | The K-lines classified. |
| `classifications` | list of object | yes | One per K-line. |
| `classifications[].bundleSha256` | string `^[0-9a-f]{64}$` | yes | The K-line bundle. |
| `classifications[].class` | string | yes | Its class. |
| `classifications[].resolved` | boolean | yes | Whether it is resolved. |
| `resolvedCount` | integer | yes | How many are resolved (lowers mon_nearmiss_backlog). |
| `candidateRuleSetRefs` | list of string (uri) | yes | Provisional candidate rule sets drafted for W2, in this frame's return (never the POD, GOV-SD-32). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "NearMissClassification",
  "schemaVersion": "0.1.0",
  "klineRefs": [
    {
      "bundleUri": "<An absolute URI>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    }
  ],
  "classifications": [
    {
      "bundleSha256": "<The K-line bundle>",
      "class": "<Its class>",
      "resolved": "<boolean>"
    }
  ],
  "resolvedCount": "<integer>",
  "candidateRuleSetRefs": [
    "<An absolute URI>"
  ]
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
