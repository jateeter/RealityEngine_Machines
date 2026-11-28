---
template: quorum-keyring
templateVersion: "0.1"
assetTypeId: QUORUM-KEYRING
schema: https://opencommons.org/schemas/reality-engine/quorum-keyring.schema.json
schemaVersion: "0.1.0"
rdfClass: re:QuorumKeyring
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Approval-quorum keyring and its rotation

Template 0.1 for `QUORUM-KEYRING`. The approval quorum's keyring: its members' keys by org unit, and a rotation's invalidations.

| | |
|---|---|
| Produced by | aigov-key-rotation-coordinator on GOV17_quorum-key-revocation-lifecycle |
| Approval | the approval quorum approves the rotation |
| Stored as | pod-asset |
| Workflows | W6 |
| Depends on | none |
| Feeds | EMERGENCY-EPOCH-RECORD, QUORUM-LEDGER |
| Contract | [`quorum-keyring.schema.json`](../schemas/quorum-keyring.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"QuorumKeyring"` | yes | re:QuorumKeyring. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `keyringEpoch` | integer | yes | The keyring's epoch. |
| `targetMachine` | `"GOV17_quorum-key-revocation-lifecycle"` | yes | The machine (rule 7). |
| `crlDistributionPoint` | string (uri) | yes | An absolute URI. |
| `members` | list of object | yes | At least one active member per org unit. |
| `members[].principalWebId` | string (uri) | yes | A person's or service's WebID. |
| `members[].department` | `Risk` \| `Engineering` \| `Legal` | yes | The member's org unit. |
| `members[].publicKeyJwk` | object | yes | The member's Ed25519 public key. |
| `members[].publicKeyJwk.kty` | `"OKP"` | yes |  |
| `members[].publicKeyJwk.crv` | `"Ed25519"` | yes |  |
| `members[].publicKeyJwk.x` | string `^[A-Za-z0-9_-]+$` | yes | base64url, unpadded. |
| `members[].publicKeyJwk.kid` | string | yes |  |
| `members[].status` | `active` \| `revoked` \| `rotated` | yes | The key's state. |
| `members[].leafExpiresAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `invalidatedContinuations` | list of object | yes | Continuations invalidated by a revocation. |
| `invalidatedContinuations[].frameId` | string `^frame-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle frame id. |
| `invalidatedContinuations[].continuationId` | string `^k[0-9]+$` | yes | A lifecycle continuation id within its frame. |
| `proof` | object | yes | Ed25519 over the RFC 8785 canonical form of the document without `proof`, as the lifecycle signs receipts (GOV-SD-29 rule 4). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "QuorumKeyring",
  "schemaVersion": "0.1.0",
  "keyringEpoch": "<integer>",
  "targetMachine": "GOV17_quorum-key-revocation-lifecycle",
  "crlDistributionPoint": "<An absolute URI>",
  "members": [
    {
      "principalWebId": "<A person's or service's WebID>",
      "department": "<Risk | Engineering | Legal>",
      "publicKeyJwk": {
        "kty": "OKP",
        "crv": "Ed25519",
        "x": "<base64url, unpadded>",
        "kid": "<string>"
      },
      "status": "<active | revoked | rotated>",
      "leafExpiresAt": "<An RFC 3339 date-time>"
    }
  ],
  "invalidatedContinuations": [
    {
      "frameId": "<A lifecycle frame id>",
      "continuationId": "<A lifecycle continuation id within its frame>"
    }
  ],
  "proof": {
    "canonicalization": "RFC8785",
    "signatureAlgorithm": "Ed25519",
    "kid": "<The signing key's id (its JWK thumbprint)>",
    "signature": "<The signature>"
  }
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
