---
template: statement-of-applicability
templateVersion: "0.1"
assetTypeId: STATEMENT-OF-APPLICABILITY
schema: https://opencommons.org/schemas/reality-engine/statement-of-applicability.schema.json
schemaVersion: "0.1.0"
rdfClass: re:StatementOfApplicability
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# ISO/IEC 42001 Statement of Applicability

Template 0.1 for `STATEMENT-OF-APPLICABILITY`. The ISO/IEC 42001 Annex A Statement of Applicability the evidence pack is assembled against.

| | |
|---|---|
| Produced by | aigov-control-crosswalk-assembler on GOV13_control-crosswalk-assembler |
| Approval | preparer, a distinct approver and the external lead auditor |
| Stored as | pod-asset |
| Workflows | W5 |
| Depends on | none |
| Feeds | AUDITOR-EVIDENCE-PACK |
| Contract | [`statement-of-applicability.schema.json`](../schemas/statement-of-applicability.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"StatementOfApplicability"` | yes | re:StatementOfApplicability. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `systemScope` | object | yes | What it covers. |
| `systemScope.instanceUUID` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `systemScope.ruleEpoch` | integer | yes | The epoch. |
| `systemScope.governingDomain` | `"ai-governance-regime"` | yes | This domain. |
| `controlMatrix` | list of object | yes | One row per Annex A control (editions pinned in step 3, GOV-R28). |
| `controlMatrix[].controlId` | string | yes | The control. |
| `controlMatrix[].objective` | string | yes | Its objective. |
| `controlMatrix[].applicable` | boolean | yes | Whether it applies. |
| `controlMatrix[].justification` | string | yes | Why, either way. |
| `controlMatrix[].mechanism` | string | yes | What implements it here. |
| `controlMatrix[].evidenceAssetTypes` | list of string | yes | The asset types that evidence it. |
| `auditorProcedure` | list of string | yes | The checks an auditor runs on the pack. |
| `signOffRecord` | list of object | yes | Preparer, approver, external lead auditor. |
| `signOffRecord[].role` | `preparer` \| `approver` \| `external-lead-auditor` | yes | The role. |
| `signOffRecord[].principalWebId` | string (uri) | yes | A person's or service's WebID. |
| `signOffRecord[].receiptId` | string `^rcpt-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` or null | yes, may be null |  |
| `signOffRecord[].signedAt` | string (date-time) or null | yes, may be null |  |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "StatementOfApplicability",
  "schemaVersion": "0.1.0",
  "systemScope": {
    "instanceUUID": "<A UUID, lowercase>",
    "ruleEpoch": "<integer>",
    "governingDomain": "ai-governance-regime"
  },
  "controlMatrix": [
    {
      "controlId": "<The control>",
      "objective": "<Its objective>",
      "applicable": "<boolean>",
      "justification": "<Why, either way>",
      "mechanism": "<What implements it here>",
      "evidenceAssetTypes": [
        "<string>"
      ]
    }
  ],
  "auditorProcedure": [
    "<string>"
  ],
  "signOffRecord": [
    {
      "role": "<preparer | approver | external-lead-auditor>",
      "principalWebId": "<A person's or service's WebID>",
      "receiptId": "<>",
      "signedAt": "<>"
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
