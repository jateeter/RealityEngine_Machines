---
template: proven-rule-set
templateVersion: "0.1"
assetTypeId: PROVEN-RULE-SET
schema: https://opencommons.org/schemas/reality-engine/proven-rule-set.schema.json
schemaVersion: "0.1.0"
rdfClass: re:ProvenRuleSet
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Proven rule bundle: a candidate whose replay passed and whose parity holds

Template 0.1 for `PROVEN-RULE-SET`. A candidate rule set memorialized in the POD once its replay passed and its parity holds (GOV-SD-32). Its bytes are the candidate's.

| | |
|---|---|
| Produced by | aigov-near-miss-triage on GOV09_near-miss-backlog-enforcer |
| Approval | the W2 approval quorum signs it (QUORUM-LEDGER) |
| Stored as | pod-asset (written into the W2 frame by the near-miss triage agent, which holds pod.write for proven sets only (GOV-SD-32)) |
| Workflows | W2 |
| Depends on | CANDIDATE-RULE-SET, PARITY-CERTIFICATE, REPLAY-REPORT |
| Feeds | QUORUM-LEDGER |
| Contract | [`proven-rule-set.schema.json`](../schemas/proven-rule-set.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"ProvenRuleSet"` | yes | re:ProvenRuleSet. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `ruleEpoch` | integer | yes | The epoch it would become. |
| `rules` | list of object | yes | The machine files in the bundle. |
| `rules[].machineFile` | string | yes | The machine file. |
| `rules[].sha256` | string `^[0-9a-f]{64}$` | yes | Its bytes. |
| `origin` | object | yes | Where the candidate came from. |
| `origin.kind` | `near-miss-triage` \| `author` | yes | Who drafted it. |
| `origin.klineRefs` | list of object | yes | The near-miss K-lines it answers. |
| `bundleSha256` | string `^[0-9a-f]{64}$` | yes | The RFC 8785 form of `rules`; the provisional candidate's and the replay's. |
| `provisionalCandidate` | object | yes | The frame return that held the provisional set. |
| `provisionalCandidate.frameId` | string `^frame-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle frame id. |
| `provisionalCandidate.receiptId` | string `^rcpt-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle receipt id. |
| `replay` | object | yes | The REPLAY-REPORT that proved it: a frame return of the W2 frame. |
| `replay.frameId` | string `^frame-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle frame id. |
| `replay.receiptId` | string `^rcpt-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | yes | A lifecycle receipt id. |
| `replay.candidateBundleSha256` | string `^[0-9a-f]{64}$` | yes | The bundle the report replayed: equals bundleSha256. |
| `parityCertificate` | object | yes | The PARITY-CERTIFICATE it holds under. |
| `parityCertificate.certificateId` | string (uri) | yes | An absolute URI. |
| `parityCertificate.corpusGitCommit` | string `^[0-9a-f]{40}$` | yes | A full git commit SHA. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "ProvenRuleSet",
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
  "bundleSha256": "<The RFC 8785 form of `rules`; the provisional candidate's and the replay's>",
  "provisionalCandidate": {
    "frameId": "<A lifecycle frame id>",
    "receiptId": "<A lifecycle receipt id>"
  },
  "replay": {
    "frameId": "<A lifecycle frame id>",
    "receiptId": "<A lifecycle receipt id>",
    "candidateBundleSha256": "<The bundle the report replayed: equals bundleSha256>"
  },
  "parityCertificate": {
    "certificateId": "<An absolute URI>",
    "corpusGitCommit": "<A full git commit SHA>"
  }
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
