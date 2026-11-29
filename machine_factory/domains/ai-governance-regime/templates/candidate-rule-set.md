---
template: candidate-rule-set
templateVersion: "0.1"
assetTypeId: CANDIDATE-RULE-SET
schema: https://opencommons.org/schemas/reality-engine/candidate-rule-set.schema.json
schemaVersion: "0.1.0"
rdfClass: re:CandidateRuleSet
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Provisional candidate rule bundle for a new rule epoch

Template 0.1 for `CANDIDATE-RULE-SET`. Provisional candidate rules for a new rule epoch, from near-miss triage or an author: a frame return, never a POD document (GOV-SD-32).

| | |
|---|---|
| Produced by | aigov-near-miss-triage on GOV09_near-miss-backlog-enforcer |
| Approval | none: provisional until the replay passes and parity holds (GOV-SD-32) |
| Stored as | frame-return (provisional sets are never memorialized in the POD (GOV-SD-32): the triage agent drafts them into its frame's return, and W2 replays and certifies them from there) |
| Workflows | W2, W3 |
| Depends on | none |
| Feeds | PARITY-CERTIFICATE, PROVEN-RULE-SET, REPLAY-REPORT |
| Contract | [`candidate-rule-set.schema.json`](../schemas/candidate-rule-set.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"CandidateRuleSet"` | yes | re:CandidateRuleSet. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `ruleEpoch` | integer | yes | The epoch it would become. |
| `rules` | list of object | yes | The machine files in the bundle. |
| `rules[].machineFile` | string | yes | The machine file. |
| `rules[].sha256` | string `^[0-9a-f]{64}$` | yes | Its bytes. |
| `origin` | object | yes | Where the candidate came from. |
| `origin.kind` | `near-miss-triage` \| `author` | yes | Who drafted it. |
| `origin.klineRefs` | list of object | yes | The near-miss K-lines it answers. |
| `bundleSha256` | string `^[0-9a-f]{64}$` | yes | The RFC 8785 form of `rules`. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "CandidateRuleSet",
  "schemaVersion": "0.1.0",
  "ruleEpoch": "<integer>",
  "rules": [
    {
      "machineFile": "<The machine file>",
      "sha256": "<Its bytes>"
    }
  ],
  "origin": {
    "kind": "<near-miss-triage | author>",
    "klineRefs": [
      {
        "bundleUri": "<An absolute URI>",
        "sha256": "<SHA-256, lowercase hex, no prefix (GOV-SD-29 rule 3)>"
      }
    ]
  },
  "bundleSha256": "<The RFC 8785 form of `rules`>"
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
