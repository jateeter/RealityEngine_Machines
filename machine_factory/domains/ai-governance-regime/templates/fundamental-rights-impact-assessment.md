---
template: fundamental-rights-impact-assessment
templateVersion: "0.1"
assetTypeId: FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT
schema: https://opencommons.org/schemas/reality-engine/fundamental-rights-impact-assessment.schema.json
schemaVersion: "0.1.0"
rdfClass: re:FundamentalRightsImpactAssessment
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# EU AI Act Art. 27 fundamental rights impact assessment (FRIA)

Template 0.1 for `FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT`. The EU AI Act Art. 27 fundamental rights impact assessment (FRIA).

| | |
|---|---|
| Produced by | aigov-dossier-preparer on GOV01_impact-dossier-lifecycle |
| Approval | distinct-human approval (T15) |
| Stored as | pod-asset |
| Workflows | W1 |
| Depends on | none |
| Feeds | TASK-SUFFICIENCY-DOSSIER |
| Contract | [`fundamental-rights-impact-assessment.schema.json`](../schemas/fundamental-rights-impact-assessment.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"FundamentalRightsImpactAssessment"` | yes | re:FundamentalRightsImpactAssessment. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `targetDomainId` | string | yes | The domain under admission. |
| `regulatoryClassification` | object | yes | The target domain's classification. Strings until step 3 pins the frameworks' editions (GOV-SD-29 rule 6). |
| `fundamentalRightsAssessment` | object | yes | The assessment. |
| `fundamentalRightsAssessment.affectedGroups` | list of string | yes | The groups affected. |
| `fundamentalRightsAssessment.fundamentalRightsImpacts` | string | yes | The impacts on fundamental rights. |
| `fundamentalRightsAssessment.humanOversightProtocol` | string | yes | The human oversight in place. |
| `unresolvedSections` | list of object | yes | Sections the evidence does not settle. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "FundamentalRightsImpactAssessment",
  "schemaVersion": "0.1.0",
  "targetDomainId": "<The domain under admission>",
  "regulatoryClassification": {
    "euAiActRiskTier": "<string>",
    "iso42005ImpactLevel": "<string>",
    "intendedPurpose": "<string>"
  },
  "fundamentalRightsAssessment": {
    "affectedGroups": [
      "<string>"
    ],
    "fundamentalRightsImpacts": "<The impacts on fundamental rights>",
    "humanOversightProtocol": "<The human oversight in place>"
  },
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
