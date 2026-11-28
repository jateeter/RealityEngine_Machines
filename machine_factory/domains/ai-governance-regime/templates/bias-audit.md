---
template: bias-audit
templateVersion: "0.1"
assetTypeId: BIAS-AUDIT
schema: https://opencommons.org/schemas/reality-engine/bias-audit.schema.json
schemaVersion: "0.1.0"
rdfClass: re:BiasAudit
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Data-lineage and socio-technical bias audit

Template 0.1 for `BIAS-AUDIT`. Data lineage and the socio-technical bias audit; required for high-risk domains.

| | |
|---|---|
| Produced by | aigov-bias-audit-preparer on GOV03_socio-technical-bias-audit |
| Approval | auditor sign-off |
| Stored as | pod-asset |
| Workflows | W1 |
| Depends on | none |
| Feeds | TASK-SUFFICIENCY-DOSSIER |
| Contract | [`bias-audit.schema.json`](../schemas/bias-audit.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"BiasAudit"` | yes | re:BiasAudit. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `targetDomainId` | string | yes | The domain under admission. |
| `dataLineage` | list of object | yes | Every dataset in scope. |
| `dataLineage[].datasetId` | string | yes | The dataset. |
| `dataLineage[].sha256` | string `^[0-9a-f]{64}$` | yes | Its bytes. |
| `dataLineage[].origin` | string | yes | Where it came from. |
| `biasFindings` | list of object | yes | The findings. |
| `biasFindings[].finding` | string | yes | What was found. |
| `biasFindings[].severity` | string | yes | How serious, on the auditor's scale. |
| `biasFindings[].mitigation` | string | yes | What mitigates it, or why none. |
| `unresolvedSections` | list of object | yes | Sections the evidence does not settle. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "BiasAudit",
  "schemaVersion": "0.1.0",
  "targetDomainId": "<The domain under admission>",
  "dataLineage": [
    {
      "datasetId": "<The dataset>",
      "sha256": "<Its bytes>",
      "origin": "<Where it came from>"
    }
  ],
  "biasFindings": [
    {
      "finding": "<What was found>",
      "severity": "<How serious, on the auditor's scale>",
      "mitigation": "<What mitigates it, or why none>"
    }
  ],
  "unresolvedSections": [
    {
      "section": "<string>",
      "reason": "<string>"
    }
  ]
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
