---
template: aibom-manifest
templateVersion: "0.1"
assetTypeId: AIBOM
schema: https://opencommons.org/schemas/reality-engine/aibom-manifest.schema.json
schemaVersion: "0.1.0"
rdfClass: re:AIBOMManifest
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# AI bill of materials: models, quantizations, taps, dictionaries and runtime digests

Template 0.1 for `AIBOM`. Pins every model, quantization, residual tap, SAE dictionary and engine build in use; lists what cannot be pinned.

| | |
|---|---|
| Produced by | aigov-aibom-assembler on GOV05_aibom-provenance-pin |
| Approval | none: the AIBOM verifier decides (gate_aibom_pinned) |
| Stored as | pod-asset |
| Workflows | W1, W2, W5 |
| Depends on | none |
| Feeds | AUDITOR-EVIDENCE-PACK, QUORUM-LEDGER |
| Contract | [`aibom-manifest.schema.json`](../schemas/aibom-manifest.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"AIBOMManifest"` | yes | re:AIBOMManifest. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `instanceUUID` | string `^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | The governing engine instance. |
| `ruleEpoch` | integer | yes | The rule epoch it pins for. |
| `createdAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `foundationModel` | object | yes | The foundation model. |
| `foundationModel.modelId` | string | yes | The model, as the universe names it. |
| `foundationModel.modelDigestSha256` | string `^[0-9a-f]{64}$` | yes | The weights' SHA-256. |
| `foundationModel.quantizationBuild` | string | yes | The quantization and runtime build. |
| `foundationModel.neuraleseTap` | object | yes | The residual-stream tap (Design in V0.19, section 12.2). |
| `foundationModel.neuraleseTap.enabled` | boolean | yes | Whether a tap is in use. |
| `foundationModel.neuraleseTap.tapLayer` | integer | no | The tapped layer. |
| `foundationModel.neuraleseTap.selectedNodesCount` | integer | no | Nodes selected per presentation. |
| `foundationModel.neuraleseTap.isreBandOffset` | integer | no | Its ISRE band; above the clone space [20480:86015]. |
| `foundationModel.neuraleseTap.calibrationRule` | string | no | How the selection was calibrated. |
| `topKSaeDictionary` | object or null | yes, may be null | The TopK SAE dictionary; null when no tap is in use. |
| `topKSaeDictionary.dictionaryId` | string | yes | The dictionary. |
| `topKSaeDictionary.dictionarySha256` | string `^[0-9a-f]{64}$` | yes | Its bytes. |
| `topKSaeDictionary.sparsityKf` | integer | yes | Active features per record (k_f). |
| `topKSaeDictionary.deadFeatureRateMeasured` | number | yes | Dead features over the sweep, 0..1 (TC-NEU-02 asks at most 0.20). |
| `topKSaeDictionary.tcNeu01GatePass` | boolean | yes | TC-NEU-01's outcome: exactly k_f non-zero features at every tap depth. |
| `topKSaeDictionary.tcNeu02GatePass` | boolean | yes | TC-NEU-02's outcome. |
| `runtimeBinaries` | object | yes | The engine builds the rules run on. |
| `runtimeBinaries.votingEngines` | list of object | yes | The five voters (QUORUM_CONTRACT.md v2.0, CI#839). |
| `runtimeBinaries.votingEngines[].runtime` | `RealityEngine_CPP` \| `RealityEngine_LSP` \| `RealityEngine_Scala` \| `RealityEngine_Rust` \| `RealityEngine_GO` | yes | The voting engine. |
| `runtimeBinaries.votingEngines[].commitSha` | string `^[0-9a-f]{40}$` | yes | The commit it was built from. |
| `runtimeBinaries.votingEngines[].buildSha256` | string `^[0-9a-f]{64}$` | yes | Its artifact's SHA-256. |
| `runtimeBinaries.followers` | list of object | yes | The conformance followers in the run. |
| `runtimeBinaries.followers[].runtime` | `RealityEngine_Manager` | yes | The follower. |
| `runtimeBinaries.followers[].commitSha` | string `^[0-9a-f]{40}$` | yes | The commit it was built from. |
| `runtimeBinaries.followers[].buildSha256` | string `^[0-9a-f]{64}$` | yes | Its artifact's SHA-256. |
| `runtimeBinaries.parityRecordSha256` | string `^[0-9a-f]{64}$` | yes | The regression run report the builds were checked in. |
| `unpinnedItems` | list of object | yes | Items the assembler could not pin. |
| `unpinnedItems[].item` | string | yes | What. |
| `unpinnedItems[].reason` | string | yes | Why not. |
| `proof` | object | yes | Ed25519 over the RFC 8785 canonical form of the document without `proof`, as the lifecycle signs receipts (GOV-SD-29 rule 4). |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "AIBOMManifest",
  "schemaVersion": "0.1.0",
  "instanceUUID": "<The governing engine instance>",
  "ruleEpoch": "<integer>",
  "createdAt": "<An RFC 3339 date-time>",
  "foundationModel": {
    "modelId": "<The model, as the universe names it>",
    "modelDigestSha256": "<The weights' SHA-256>",
    "quantizationBuild": "<The quantization and runtime build>",
    "neuraleseTap": {
      "enabled": "<boolean>"
    }
  },
  "topKSaeDictionary": {
    "dictionaryId": "<The dictionary>",
    "dictionarySha256": "<Its bytes>",
    "sparsityKf": "<integer>",
    "deadFeatureRateMeasured": "<number>",
    "tcNeu01GatePass": "<boolean>",
    "tcNeu02GatePass": "<boolean>"
  },
  "runtimeBinaries": {
    "votingEngines": [
      {
        "runtime": "<RealityEngine_CPP | RealityEngine_LSP | RealityEngine_Scala | RealityEngine_Rust | RealityEngine_GO>",
        "commitSha": "<The commit it was built from>",
        "buildSha256": "<Its artifact's SHA-256>"
      }
    ],
    "followers": [
      {
        "runtime": "<RealityEngine_Manager>",
        "commitSha": "<The commit it was built from>",
        "buildSha256": "<Its artifact's SHA-256>"
      }
    ],
    "parityRecordSha256": "<The regression run report the builds were checked in>"
  },
  "unpinnedItems": [
    {
      "item": "<What>",
      "reason": "<Why not>"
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
