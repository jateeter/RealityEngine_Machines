---
template: emergency-epoch-record
templateVersion: "0.1"
assetTypeId: EMERGENCY-EPOCH-RECORD
schema: https://opencommons.org/schemas/reality-engine/emergency-epoch-record.schema.json
schemaVersion: "0.1.0"
rdfClass: re:EmergencyEpochOverride
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Break-glass emergency epoch and its lease

Template 0.1 for `EMERGENCY-EPOCH-RECORD`. A break-glass emergency epoch: two root-token holders, a bounded lease and its queued ratification.

| | |
|---|---|
| Produced by | aigov-break-glass-coordinator on GOV15_break-glass-emergency-override |
| Approval | two root-token holders activate; the quorum ratifies in W2 |
| Stored as | pod-asset (written into the emergency frame by the coordinator, which holds pod.write (GOV-SD-30); the received shapes modelled it as a frame (re:EmergencyEpochOverrideFrame)) |
| Workflows | W6 |
| Depends on | QUORUM-KEYRING |
| Feeds | none |
| Contract | [`emergency-epoch-record.schema.json`](../schemas/emergency-epoch-record.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"EmergencyEpochOverride"` | yes | re:EmergencyEpochOverride. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `overrideId` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `targetMachine` | `"GOV15_break-glass-emergency-override"` | yes | The machine (rule 7). |
| `targetCorpusBundle` | object | yes | The emergency bundle. |
| `rootHardwareTokenSignatures` | list of object | yes | The two root-token holders' signatures (dual tokens, HARDENING_TRANSITION_RULES.md). |
| `rootHardwareTokenSignatures[].holderWebId` | string (uri) | yes | A person's or service's WebID. |
| `rootHardwareTokenSignatures[].kid` | string | yes | The token's key id. |
| `rootHardwareTokenSignatures[].signature` | string `^[A-Za-z0-9_-]+$` | yes | base64url, unpadded. |
| `ttlSeconds` | integer | yes | The lease, at most 4 hours (HARDENING_TRANSITION_RULES.md). |
| `issuedAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `expiresAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `ratificationFrameId` | string `^frame-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | The W2 frame queued to ratify it. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "EmergencyEpochOverride",
  "schemaVersion": "0.1.0",
  "overrideId": "<A UUID, lowercase>",
  "targetMachine": "GOV15_break-glass-emergency-override",
  "targetCorpusBundle": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "rootHardwareTokenSignatures": [
    {
      "holderWebId": "<A person's or service's WebID>",
      "kid": "<The token's key id>",
      "signature": "<base64url, unpadded>"
    }
  ],
  "ttlSeconds": "<integer>",
  "issuedAt": "<An RFC 3339 date-time>",
  "expiresAt": "<An RFC 3339 date-time>",
  "ratificationFrameId": "<The W2 frame queued to ratify it>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
