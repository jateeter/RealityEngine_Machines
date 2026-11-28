---
template: egress-log
templateVersion: "0.1"
assetTypeId: EGRESS-PROVENANCE-LOG
schema: https://opencommons.org/schemas/reality-engine/egress-log.schema.json
schemaVersion: "0.1.0"
rdfClass: re:EgressProvenanceRecord
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Egress provenance and transparency log (Art. 50)

Template 0.1 for `EGRESS-PROVENANCE-LOG`. One outbound message's provenance and GOV10's decision, written by the lifecycle after the decision, off the release path (GOV-SD-28).

| | |
|---|---|
| Produced by | aigov-egress-provenance-tagger on GOV10_synthetic-transparency-gate |
| Approval | release of a held message by a human |
| Stored as | lifecycle-log |
| Workflows | W4, W5 |
| Depends on | none |
| Feeds | AUDITOR-EVIDENCE-PACK |
| Contract | [`egress-log.schema.json`](../schemas/egress-log.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"EgressProvenanceRecord"` | yes | re:EgressProvenanceRecord. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `recordId` | string (uri) | yes | An absolute URI. |
| `timestamp` | string (date-time) | yes | An RFC 3339 date-time. |
| `egressMessageId` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `outboundProtocol` | `A2A` \| `MCP` \| `ACP` \| `Webhook` | yes | The boundary it crossed. |
| `destinationEndpoint` | string (uri) | yes | An absolute URI. |
| `syntheticProvenance` | object | yes | The message's provenance markings. |
| `syntheticProvenance.manifestPresent` | boolean | yes | Whether a provenance manifest is attached. |
| `syntheticProvenance.manifestSha256` | string `^[0-9a-f]{64}$` or null | yes, may be null | The manifest's bytes. |
| `syntheticProvenance.machineReadableNotice` | string or null | yes, may be null | The Art. 50 machine-readable notice. |
| `syntheticProvenance.originatingModelDigest` | string `^[0-9a-f]{64}$` or null | yes, may be null | The model that produced the content. |
| `transparencyGate` | object | yes | GOV10's decision. |
| `transparencyGate.machineId` | `"GOV10_synthetic-transparency-gate"` | yes | The gate. |
| `transparencyGate.decision` | `PERMITTED_MARKED` \| `HELD` \| `RELEASED_BY_HUMAN` | yes | The outcome. |
| `transparencyGate.decidedAt` | object | yes | The step it was decided in. |
| `transparencyGate.releasedBy` | string (uri) or null | yes, may be null | Who released a held message. |
| `proof` | object | yes | Ed25519 over the RFC 8785 canonical form of the document without `proof`, as the lifecycle signs receipts (GOV-SD-29 rule 4). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "EgressProvenanceRecord",
  "schemaVersion": "0.1.0",
  "recordId": "<An absolute URI>",
  "timestamp": "<An RFC 3339 date-time>",
  "egressMessageId": "<A UUID, lowercase>",
  "outboundProtocol": "<A2A | MCP | ACP | Webhook>",
  "destinationEndpoint": "<An absolute URI>",
  "syntheticProvenance": {
    "manifestPresent": "<boolean>",
    "manifestSha256": "<The manifest's bytes>",
    "machineReadableNotice": "<The Art. 50 machine-readable notice>",
    "originatingModelDigest": "<The model that produced the content>"
  },
  "transparencyGate": {
    "machineId": "GOV10_synthetic-transparency-gate",
    "decision": "<PERMITTED_MARKED | HELD | RELEASED_BY_HUMAN>",
    "decidedAt": {
      "instance": "<A UUID, lowercase>",
      "lamport": "<integer>",
      "commit": "<integer>",
      "step": "<integer>"
    },
    "releasedBy": "<Who released a held message>"
  },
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
