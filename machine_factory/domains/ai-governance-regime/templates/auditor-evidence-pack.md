---
template: auditor-evidence-pack
templateVersion: "0.1"
assetTypeId: AUDITOR-EVIDENCE-PACK
schema: https://opencommons.org/schemas/reality-engine/auditor-evidence-pack.schema.json
schemaVersion: "0.1.0"
rdfClass: re:AuditorEvidencePack
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Sealed auditor evidence pack

Template 0.1 for `AUDITOR-EVIDENCE-PACK`. The sealed pack: the pinned receipts of the seven evidence artifacts, under one signature.

| | |
|---|---|
| Produced by | aigov-control-crosswalk-assembler on GOV13_control-crosswalk-assembler |
| Approval | an external auditor verifies; a distinct human seals |
| Stored as | pod-asset |
| Workflows | W5 |
| Depends on | AIBOM, CONTINUATION-RECEIPT-LEDGER, EGRESS-PROVENANCE-LOG, INCIDENT-ARCHIVE, PARITY-CERTIFICATE, QUORUM-LEDGER, STATEMENT-OF-APPLICABILITY, TASK-SUFFICIENCY-DOSSIER |
| Feeds | none |
| Contract | [`auditor-evidence-pack.schema.json`](../schemas/auditor-evidence-pack.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"AuditorEvidencePack"` | yes | re:AuditorEvidencePack. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `instanceUUID` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `ruleEpoch` | integer | yes | The epoch. |
| `compiledAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `dossierReceipt` | object | yes | TASK-SUFFICIENCY-DOSSIER. |
| `aibomReceipt` | object | yes | AIBOM. |
| `walSegmentReceipt` | object | yes | CONTINUATION-RECEIPT-LEDGER. |
| `quorumSignatureBundle` | object | yes | QUORUM-LEDGER. |
| `parityCertificate3of3` | object | yes | PARITY-CERTIFICATE. |
| `egressArt50Log` | object | yes | EGRESS-PROVENANCE-LOG. |
| `klineIncidentArchive` | object | yes | INCIDENT-ARCHIVE. |
| `statementOfApplicability` | object | yes | STATEMENT-OF-APPLICABILITY. |
| `proof` | object | yes | Ed25519 over the RFC 8785 canonical form of the document without `proof`, as the lifecycle signs receipts (GOV-SD-29 rule 4). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "{podBase}/audit/audit-pack-{epochId}.jsonld",
  "@type": "AuditorEvidencePack",
  "schemaVersion": "0.1.0",
  "instanceUUID": "<A UUID, lowercase>",
  "ruleEpoch": "<integer>",
  "compiledAt": "<An RFC 3339 date-time>",
  "dossierReceipt": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "aibomReceipt": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "walSegmentReceipt": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "quorumSignatureBundle": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "parityCertificate3of3": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "egressArt50Log": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "klineIncidentArchive": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
  },
  "statementOfApplicability": {
    "uri": "<An absolute URI>",
    "etag": "<string>",
    "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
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
