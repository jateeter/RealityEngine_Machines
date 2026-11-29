---
template: replay-report
templateVersion: "0.1"
assetTypeId: REPLAY-REPORT
schema: https://opencommons.org/schemas/reality-engine/replay-report.schema.json
schemaVersion: "0.1.0"
rdfClass: re:ReplayReport
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Sandbox replay of the candidate rules over near-miss K-lines

Template 0.1 for `REPLAY-REPORT`. What the candidate rules fire on, and what they silence, over near-miss K-lines in a sandbox.

| | |
|---|---|
| Produced by | aigov-replay-analyst on GOV04_rule-epoch-promotion |
| Approval | none: the machine decides (replay-pass, replay-fail) |
| Stored as | frame-return (the analyst writes the step's return, not a POD document (it holds no pod.write)) |
| Workflows | W2 |
| Depends on | CANDIDATE-RULE-SET |
| Feeds | PROVEN-RULE-SET, QUORUM-LEDGER |
| Contract | [`replay-report.schema.json`](../schemas/replay-report.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"ReplayReport"` | yes | re:ReplayReport. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `candidateBundleSha256` | string `^[0-9a-f]{64}$` | yes | The candidate replayed. |
| `klineRefs` | list of object | yes | The K-lines replayed. |
| `fires` | list of object | yes | Sequences that fired. |
| `fires[].sequenceId` | string | yes | The CES. |
| `fires[].count` | integer | yes | How often. |
| `silences` | list of object | yes | Sequences that fired before and no longer do. |
| `silences[].sequenceId` | string | yes | The CES. |
| `silences[].count` | integer | yes | How often. |
| `verdict` | `REPLAY_PASS` \| `REPLAY_FAIL` | yes | The replay's outcome. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "ReplayReport",
  "schemaVersion": "0.1.0",
  "candidateBundleSha256": "<The candidate replayed>",
  "klineRefs": [
    {
      "bundleUri": "<An absolute URI>",
      "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
    }
  ],
  "fires": [
    {
      "sequenceId": "<The CES>",
      "count": "<integer>"
    }
  ],
  "silences": [
    {
      "sequenceId": "<The CES>",
      "count": "<integer>"
    }
  ],
  "verdict": "<REPLAY_PASS | REPLAY_FAIL>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
