---
template: serious-incident-notice
templateVersion: "0.1"
assetTypeId: SERIOUS-INCIDENT-NOTICE
schema: https://opencommons.org/schemas/reality-engine/serious-incident-notice.schema.json
schemaVersion: "0.1.0"
rdfClass: re:SeriousIncidentNotice
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# EU AI Act Art. 73 serious incident notice

Template 0.1 for `SERIOUS-INCIDENT-NOTICE`. The statutory notice of a serious incident, drafted by the responder and filed by a human.

| | |
|---|---|
| Produced by | aigov-incident-responder on GOV12_serious-incident-responder |
| Approval | a human files the notice |
| Stored as | pod-asset |
| Workflows | W5 |
| Depends on | INCIDENT-ARCHIVE |
| Feeds | none |
| Contract | [`serious-incident-notice.schema.json`](../schemas/serious-incident-notice.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"SeriousIncidentNotice"` | yes | re:SeriousIncidentNotice. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `incidentArchiveRef` | object | yes | The archived incident. |
| `regime` | string | yes | The obligation, e.g. EU AI Act Art. 73. |
| `statutoryDeadline` | string (date-time) or null | yes, may be null | From the archive's clock. |
| `noticeText` | string | yes | The notice. |
| `filedBy` | string (uri) or null | yes, may be null | Who filed it; null until filed. |
| `filedAt` | string (date-time) or null | yes, may be null | When; null until filed. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "SeriousIncidentNotice",
  "schemaVersion": "0.1.0",
  "incidentArchiveRef": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "regime": "<The obligation, e.g. EU AI Act Art. 73>",
  "statutoryDeadline": "<From the archive's clock>",
  "noticeText": "<The notice>",
  "filedBy": "<Who filed it; null until filed>",
  "filedAt": "<When; null until filed>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
