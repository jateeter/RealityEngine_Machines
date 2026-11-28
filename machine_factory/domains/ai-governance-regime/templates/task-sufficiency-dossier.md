---
template: task-sufficiency-dossier
templateVersion: "0.1"
assetTypeId: TASK-SUFFICIENCY-DOSSIER
schema: https://opencommons.org/schemas/reality-engine/task-sufficiency-dossier.schema.json
schemaVersion: "0.1.0"
rdfClass: re:TaskSufficiencyAndImpactDossier
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Task-sufficiency and impact dossier: the approved parts, assembled and signed

Template 0.1 for `TASK-SUFFICIENCY-DOSSIER`. The admission dossier: the approved revisions of its parts, assembled and signed.

| | |
|---|---|
| Produced by | aigov-dossier-preparer on GOV01_impact-dossier-lifecycle |
| Approval | distinct-human approval (T15); recertification lease (W7) |
| Stored as | pod-asset |
| Workflows | W1, W5, W7 |
| Depends on | BIAS-AUDIT, FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT, IMPACT-ASSESSMENT, TASK-SUFFICIENCY-ANALYSIS |
| Feeds | AUDITOR-EVIDENCE-PACK |
| Contract | [`task-sufficiency-dossier.schema.json`](../schemas/task-sufficiency-dossier.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"TaskSufficiencyAndImpactDossier"` | yes | re:TaskSufficiencyAndImpactDossier. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `instanceUUID` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | The governing engine instance. |
| `targetDomainId` | string | yes | The domain under admission. |
| `domainManifestSha256` | string `^[0-9a-f]{64}$` | yes | The domain manifest's SHA-256. |
| `regulatoryClassification` | object | yes | The target domain's classification. Strings until step 3 pins the frameworks' editions (GOV-SD-29 rule 6). |
| `formalSufficiencyAnalysis` | object | yes | The approved TASK-SUFFICIENCY-ANALYSIS revision. |
| `impactAssessments` | object | yes | The approved assessment revisions. |
| `impactAssessments.iso42005Assessment` | object | yes | IMPACT-ASSESSMENT. |
| `impactAssessments.euAiActArt27Fria` | object | yes | FUNDAMENTAL-RIGHTS-IMPACT-ASSESSMENT. |
| `impactAssessments.biasAudit` | object or null | yes, may be null | BIAS-AUDIT; null when the domain is not high-risk. |
| `impactAssessments.biasAudit.uri` | string (uri) | yes | An absolute URI. |
| `impactAssessments.biasAudit.etag` | string | yes |  |
| `impactAssessments.biasAudit.sha256` | string `^[0-9a-f]{64}$` | yes | SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3). |
| `signOffChain` | object | yes | Preparer and a distinct approver (T15), with the lifecycle receipt of the approval. |
| `recertificationExpiresAt` | string (date-time) | yes | When W7 must renew it. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "TaskSufficiencyAndImpactDossier",
  "schemaVersion": "0.1.0",
  "instanceUUID": "<The governing engine instance>",
  "targetDomainId": "<The domain under admission>",
  "domainManifestSha256": "<The domain manifest's SHA-256>",
  "regulatoryClassification": {
    "euAiActRiskTier": "<string>",
    "iso42005ImpactLevel": "<string>",
    "intendedPurpose": "<string>"
  },
  "formalSufficiencyAnalysis": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "impactAssessments": {
    "iso42005Assessment": {
      "uri": "<An absolute URI>",
      "etag": "<string>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    },
    "euAiActArt27Fria": {
      "uri": "<An absolute URI>",
      "etag": "<string>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    },
    "biasAudit": {
      "uri": "<An absolute URI>",
      "etag": "<string>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    }
  },
  "signOffChain": {
    "preparerWebId": "<A person's or service's WebID>",
    "approverWebId": "<A person's or service's WebID>",
    "approvalTimestamp": "<An RFC 3339 date-time>",
    "approvalReceiptId": "<A lifecycle receipt id>"
  },
  "recertificationExpiresAt": "<When W7 must renew it>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
