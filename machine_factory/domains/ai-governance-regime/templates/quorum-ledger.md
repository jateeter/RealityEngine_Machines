---
template: quorum-ledger
templateVersion: "0.1"
assetTypeId: QUORUM-LEDGER
schema: https://opencommons.org/schemas/reality-engine/quorum-ledger.schema.json
schemaVersion: "0.1.0"
rdfClass: re:GovernanceQuorumAndReleaseLedger
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Governance approval quorum and release-envelope ledger

Template 0.1 for `QUORUM-LEDGER`. The approval quorum's signatures over a candidate, and the release envelope it issues.

| | |
|---|---|
| Produced by | aigov-quorum-bundle-assembler on GOV06_quorum-consensus-monitor |
| Approval | q-of-n signers by org unit (approval quorum, GOV-SD-13) |
| Stored as | pod-asset (written into the W2 frame by the assembler, which holds pod.write (GOV-SD-30)) |
| Workflows | W2, W5 |
| Depends on | AIBOM, PARITY-CERTIFICATE, PROVEN-RULE-SET, QUORUM-KEYRING, REPLAY-REPORT |
| Feeds | AUDITOR-EVIDENCE-PACK |
| Contract | [`quorum-ledger.schema.json`](../schemas/quorum-ledger.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"GovernanceQuorumAndReleaseLedger"` | yes | re:GovernanceQuorumAndReleaseLedger. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `epochId` | integer | yes | The epoch the action is for. |
| `authorizedAction` | `promote_rule_epoch` \| `ratify_emergency_epoch` \| `rotate_quorum_keyring` | yes | What the quorum approves. |
| `candidateBundleUri` | string (uri) | yes | What the quorum signs; for promote_rule_epoch, the PROVEN-RULE-SET in the POD (GOV-SD-32). |
| `candidateBundleSha256` | string `^[0-9a-f]{64}$` | yes | SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3). |
| `reClockCausalStamp` | object | yes | The governing instance's clock when the ledger opened. |
| `quorumPolicy` | object | yes | The approval quorum (GOV-SD-13), not the engine quorum. |
| `quorumPolicy.faultModel` | `crash` \| `byzantine` | yes | The fault model. |
| `quorumPolicy.n` | integer | yes | Signers. |
| `quorumPolicy.q` | integer | yes | Signatures needed. |
| `quorumPolicy.authorizedPrincipals` | list of string (uri) | yes | Who may sign. |
| `quorumPolicy.excludedPrincipals` | list of string (uri) | yes | Who may never sign: every agent identity (T15). |
| `collectedSignatures` | list of object | yes | The signatures so far. |
| `collectedSignatures[].signerWebId` | string (uri) | yes | The signer. |
| `collectedSignatures[].orgUnit` | `Risk` \| `Engineering` \| `Legal` | yes | The signer's org unit. |
| `collectedSignatures[].signedAt` | string (date-time) | yes | When. |
| `collectedSignatures[].kid` | string | yes | The signer's key id in the keyring. |
| `collectedSignatures[].signature` | string `^[A-Za-z0-9_-]+$` | yes | Ed25519 over the RFC 8785 form of the candidate bundle. |
| `releaseEnvelope` | object or null | yes, may be null | The envelope, once the quorum is met (TO-15: TTL at most 30 s). |
| `releaseEnvelope.envelopeId` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A UUID, lowercase. |
| `releaseEnvelope.authorizedAction` | `promote_rule_epoch` \| `ratify_emergency_epoch` \| `rotate_quorum_keyring` | yes | As above. |
| `releaseEnvelope.issuedAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `releaseEnvelope.expiresAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `releaseEnvelope.ttlSeconds` | integer | yes | Its TTL. |
| `quorumStatus` | `AWAITING_SIGNATURES` \| `QUORUM_MET_PERMITTED` \| `SIGNATURE_EXPIRED` \| `REJECTED` | yes | Where the quorum stands. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "GovernanceQuorumAndReleaseLedger",
  "schemaVersion": "0.1.0",
  "epochId": "<integer>",
  "authorizedAction": "<promote_rule_epoch | ratify_emergency_epoch | rotate_quorum_keyring>",
  "candidateBundleUri": "<What the quorum signs; for promote_rule_epoch, the PROVEN-RULE-SET in the POD (GOV-SD-32)>",
  "candidateBundleSha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>",
  "reClockCausalStamp": {
    "instance": "<A UUID, lowercase>",
    "lamport": "<integer>",
    "commit": "<integer>",
    "step": "<integer>"
  },
  "quorumPolicy": {
    "faultModel": "<crash | byzantine>",
    "n": "<integer>",
    "q": "<integer>",
    "authorizedPrincipals": [
      "<A person's or service's WebID>"
    ],
    "excludedPrincipals": [
      "<A person's or service's WebID>"
    ]
  },
  "collectedSignatures": [
    {
      "signerWebId": "<The signer>",
      "orgUnit": "<Risk | Engineering | Legal>",
      "signedAt": "<When>",
      "kid": "<The signer's key id in the keyring>",
      "signature": "<Ed25519 over the RFC 8785 form of the candidate bundle>"
    }
  ],
  "releaseEnvelope": {
    "envelopeId": "<A UUID, lowercase>",
    "authorizedAction": "<promote_rule_epoch | ratify_emergency_epoch | rotate_quorum_keyring>",
    "issuedAt": "<An RFC 3339 date-time>",
    "expiresAt": "<An RFC 3339 date-time>",
    "ttlSeconds": "<integer>"
  },
  "quorumStatus": "<AWAITING_SIGNATURES | QUORUM_MET_PERMITTED | SIGNATURE_EXPIRED | REJECTED>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
