---
template: kperf-parity-cert
templateVersion: "0.1"
assetTypeId: PARITY-CERTIFICATE
schema: https://opencommons.org/schemas/reality-engine/kperf-parity-cert.schema.json
schemaVersion: "0.1.0"
rdfClass: re:ParityAndTimingCertificate
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# 5-of-5 parity and timing certificate

Template 0.1 for `PARITY-CERTIFICATE`. The regression record of 5-of-5 voter parity and follower conformance for one corpus commit (QUORUM_CONTRACT.md v2.0, CI#839).

| | |
|---|---|
| Produced by | RealityEngine_CI regression-test.sh parity stages (gate_5of5_parity) |
| Approval | none: a regression record |
| Stored as | external (the regression run report today; the certificate producer is a Source to build (GOV-R20)) |
| Workflows | W2, W5 |
| Depends on | CANDIDATE-RULE-SET |
| Feeds | AUDITOR-EVIDENCE-PACK, PROVEN-RULE-SET, QUORUM-LEDGER |
| Contract | [`kperf-parity-cert.schema.json`](../schemas/kperf-parity-cert.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"ParityAndTimingCertificate"` | yes | re:ParityAndTimingCertificate. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `certificateId` | string (uri) | yes | An absolute URI. |
| `issuedAt` | string (date-time) | yes | An RFC 3339 date-time. |
| `regressionRunId` | string | yes | The regression-test.sh run. |
| `corpusGitCommit` | string `^[0-9a-f]{40}$` | yes | A full git commit SHA. |
| `votingParityVerification` | object | yes | The voters. |
| `votingParityVerification.consensusProtocol` | `"5-of-5-unanimous"` | yes | QUORUM_CONTRACT.md v2.0 (CI#839). |
| `votingParityVerification.engines` | list of object | yes | Each voter's verdict. |
| `votingParityVerification.engines[].runtime` | `RealityEngine_CPP` \| `RealityEngine_LSP` \| `RealityEngine_Scala` \| `RealityEngine_Rust` \| `RealityEngine_GO` | yes | The voter. |
| `votingParityVerification.engines[].instanceId` | string | yes | Its instance in the run. |
| `votingParityVerification.engines[].commitSha` | string `^[0-9a-f]{40}$` | yes | A full git commit SHA. |
| `votingParityVerification.engines[].verdict` | `PASS` \| `FAIL` | yes | Its result. |
| `votingParityVerification.passSetEquality` | boolean | yes | Whether all five voters' pass sets are equal. |
| `votingParityVerification.stateSha256` | string `^[0-9a-f]{64}$` | no | The agreed state hash, when they agree. |
| `conformanceFollowerStatus` | list of object | yes | Each conformance follower's verdict (QUORUM_CONTRACT.md v2.0: Manager's TypeScript PE). |
| `conformanceFollowerStatus[].runtime` | `RealityEngine_Manager` | yes | The follower. |
| `conformanceFollowerStatus[].role` | `"non-voting-conformance-follower"` | yes | QUORUM_CONTRACT.md. |
| `conformanceFollowerStatus[].commitSha` | string `^[0-9a-f]{40}$` | yes | A full git commit SHA. |
| `conformanceFollowerStatus[].verdict` | `AGREE` \| `DIFFER` \| `UNSUPPORTED` \| `UNAVAILABLE` | yes | Its result. |
| `conformanceFollowerStatus[].divergenceCount` | integer | yes | Observations where it differs. |
| `timingBenchmarksTO` | object | yes | Timing objectives (TO-1..TO-18 have no harness in V0.19). |
| `timingBenchmarksTO.status` | `NOT_MEASURED` \| `MEASURED` | yes | Whether any were measured. |
| `timingBenchmarksTO.measurements` | list of object | no | The measurements. |
| `timingBenchmarksTO.measurements[].objective` | string `^TO-([1-9]|1[0-8])$` | yes | The objective. |
| `timingBenchmarksTO.measurements[].p99` | number | yes | The measured p99. |
| `timingBenchmarksTO.measurements[].unit` | string | yes | Its unit. |
| `verdict` | `PARITY_MAINTAINED` \| `PARITY_BROKEN` \| `FOLLOWER_BLOCKED` | yes | The certificate's outcome. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "ParityAndTimingCertificate",
  "schemaVersion": "0.1.0",
  "certificateId": "<An absolute URI>",
  "issuedAt": "<An RFC 3339 date-time>",
  "regressionRunId": "<The regression-test.sh run>",
  "corpusGitCommit": "<A full git commit SHA>",
  "votingParityVerification": {
    "consensusProtocol": "5-of-5-unanimous",
    "engines": [
      {
        "runtime": "<RealityEngine_CPP | RealityEngine_LSP | RealityEngine_Scala | RealityEngine_Rust | RealityEngine_GO>",
        "instanceId": "<Its instance in the run>",
        "commitSha": "<A full git commit SHA>",
        "verdict": "<PASS | FAIL>"
      }
    ],
    "passSetEquality": "<boolean>"
  },
  "conformanceFollowerStatus": [
    {
      "runtime": "<RealityEngine_Manager>",
      "role": "non-voting-conformance-follower",
      "commitSha": "<A full git commit SHA>",
      "verdict": "<AGREE | DIFFER | UNSUPPORTED | UNAVAILABLE>",
      "divergenceCount": "<integer>"
    }
  ],
  "timingBenchmarksTO": {
    "status": "<NOT_MEASURED | MEASURED>"
  },
  "verdict": "<PARITY_MAINTAINED | PARITY_BROKEN | FOLLOWER_BLOCKED>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
