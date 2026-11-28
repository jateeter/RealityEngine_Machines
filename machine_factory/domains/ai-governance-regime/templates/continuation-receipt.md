---
template: continuation-receipt
templateVersion: "0.1"
assetTypeId: CONTINUATION-RECEIPT-LEDGER
schema: https://opencommons.org/schemas/reality-engine/continuation-receipt.schema.json
schemaVersion: "0.1.0"
rdfClass: re:ContinuationReceiptSegment
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Durable write-ahead record: hash-chained continuation receipts

Template 0.1 for `CONTINUATION-RECEIPT-LEDGER`. A frame's segment of the lifecycle's hash-chained event log, with the signed receipts it names.

| | |
|---|---|
| Produced by | localAssetStorageStack lifecycle hash-chained log (GOV-R26) |
| Approval | none: an append-only record |
| Stored as | lifecycle-log |
| Workflows | W1, W2, W5, W6 |
| Depends on | none |
| Feeds | AUDITOR-EVIDENCE-PACK |
| Contract | [`continuation-receipt.schema.json`](../schemas/continuation-receipt.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"ContinuationReceiptSegment"` | yes | re:ContinuationReceiptSegment. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `frameId` | string `^frame-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle frame id. |
| `fromSeq` | integer | yes | The first line's seq. |
| `toSeq` | integer | yes | The last line's seq. |
| `headHash` | string `^[0-9a-f]{64}$` | yes | The last line's hash. |
| `lines` | list of object | yes | The event lines, as the lifecycle wrote them. |
| `lines[].seq` | integer | yes |  |
| `lines[].at` | string (date-time) | yes | An RFC 3339 date-time. |
| `lines[].prev` | string `^[0-9a-f]{64}$` | yes | SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3). |
| `lines[].type` | string | yes |  |
| `lines[].hash` | string `^[0-9a-f]{64}$` | yes | SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3). |
| `receipts` | list of object | yes | The receipts the lines name. |
| `receipts[].id` | string `^rcpt-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle receipt id. |
| `receipts[].type` | `frame-built` \| `frame-return` \| `frame-closed` \| `frame-abandoned` \| `continuation-captured` \| `continuation-parked` \| `continuation-resumed` \| `continuation-escaped` \| `step-failed` \| `pod-written` \| `lanes-allocated` \| `lanes-released` | yes |  |
| `receipts[].issuedAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `receipts[].kid` | string | yes |  |
| `receipts[].signature` | string `^[A-Za-z0-9_-]+$` | yes | base64url, unpadded. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "ContinuationReceiptSegment",
  "schemaVersion": "0.1.0",
  "frameId": "<A lifecycle frame id>",
  "fromSeq": "<integer>",
  "toSeq": "<integer>",
  "headHash": "<The last line's hash>",
  "lines": [
    {
      "seq": "<integer>",
      "at": "<An RFC 3339 date-time>",
      "prev": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>",
      "type": "<string>",
      "hash": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    }
  ],
  "receipts": [
    {
      "id": "<A lifecycle receipt id>",
      "type": "<frame-built | frame-return | frame-closed | frame-abandoned | continuation-captured | continuation-parked | continuation-resumed | continuation-escaped | step-failed | pod-written | lanes-allocated | lanes-released>",
      "issuedAt": "<An RFC 3339 date-time>",
      "kid": "<string>",
      "signature": "<base64url, unpadded>"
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
