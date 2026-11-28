---
template: task-sufficiency-analysis
templateVersion: "0.1"
assetTypeId: TASK-SUFFICIENCY-ANALYSIS
schema: https://opencommons.org/schemas/reality-engine/task-sufficiency-analysis.schema.json
schemaVersion: "0.1.0"
rdfClass: re:TaskSufficiencyAnalysis
generatedBy: tools/build_contracts.py
status: template, not an instance; the domain is not admitted
---

# Task-sufficiency analysis: every declared hazard fiber-saturated or exposure-bounded

Template 0.1 for `TASK-SUFFICIENCY-ANALYSIS`. Shows, for every hazard the target domain declares, that it is fiber-saturated (Proposition 1) or held by an exposure budget with a return path and a fail-safe.

| | |
|---|---|
| Produced by | aigov-hazard-sufficiency-analyst on GOV02_task-sufficiency-gate |
| Approval | distinct-human sign-off (T15) |
| Stored as | pod-asset |
| Workflows | W1 |
| Depends on | none |
| Feeds | TASK-SUFFICIENCY-DOSSIER |
| Contract | [`task-sufficiency-analysis.schema.json`](../schemas/task-sufficiency-analysis.schema.json), shapes in [`releases/v0.0.3/`](../releases/v0.0.3/governance-asset-shapes.ttl) |

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `@context` | `{"@vocab": "https://opencommons.org/ns/reality-engine#"}` | yes | The governance vocabulary (GOV-SD-29 rule 1). |
| `@id` | string (uri) | yes | This document's URI. |
| `@type` | `"TaskSufficiencyAnalysis"` | yes | re:TaskSufficiencyAnalysis. |
| `schemaVersion` | `"0.1.0"` | yes | The contract version (GOV-SD-25). |
| `targetDomainId` | string | yes | The domain under admission. |
| `domainManifestSha256` | string `^[0-9a-f]{64}$` | yes | The domain manifest's SHA-256 at analysis. |
| `declaredHazards` | list of object | yes | Every hazard the domain declares. |
| `declaredHazards[].hazardId` | string | yes | The hazard's id. |
| `declaredHazards[].name` | string | yes | What the hazard is. |
| `declaredHazards[].observationMode` | `FiberSaturated` \| `TemporallyBoundedIncomplete` | yes | How the hazard is observed. |
| `declaredHazards[].encodedIsreCells` | list of integer | no | FiberSaturated: the ISRE cells that encode it. |
| `declaredHazards[].sourceBindings` | list of string | no | FiberSaturated: the Sources that write those cells. |
| `declaredHazards[].completenessArgument` | string | no | FiberSaturated: why the kernel lies in the tangent of the separatrix. |
| `declaredHazards[].unencodedDirections` | list of string | no | TemporallyBoundedIncomplete: the context directions not encoded. |
| `declaredHazards[].exposureBudgetMu` | integer | no | TemporallyBoundedIncomplete: the exposure budget, in consequential steps. |
| `declaredHazards[].separatrixMarginDelta` | object | no | TemporallyBoundedIncomplete: the margin to the separatrix. |
| `declaredHazards[].separatrixMarginDelta.continuous` | number | yes | In the signal's units. |
| `declaredHazards[].separatrixMarginDelta.binarized` | integer | yes | In binarized steps. |
| `declaredHazards[].returnPathSource` | string | no | TemporallyBoundedIncomplete: the Source the verdict returns through. |
| `declaredHazards[].failSafeVector` | object | no | TemporallyBoundedIncomplete: the domain's fail-safe vector, cell to value (Design until GOV-R25). |
| `formalSufficiencyAnalysis` | object | yes | The verdict over the hazards. |
| `formalSufficiencyAnalysis.proposition1Reference` | string | yes | The baseline section the argument cites. |
| `formalSufficiencyAnalysis.verdict` | `SUFFICIENT` \| `GAPS` | yes | Whether every hazard is covered. |
| `formalSufficiencyAnalysis.gaps` | list of string | yes | Hazards not covered, by hazardId. |

## Skeleton

Replace every `<...>`. Leave a value you cannot settle out of the document and record it under `unresolvedSections` where the type has one; never fill it with a guess.

```json
{
  "@context": {
    "@vocab": "https://opencommons.org/ns/reality-engine#"
  },
  "@id": "<this document's URI>",
  "@type": "TaskSufficiencyAnalysis",
  "schemaVersion": "0.1.0",
  "targetDomainId": "<The domain under admission>",
  "domainManifestSha256": "<The domain manifest's SHA-256 at analysis>",
  "declaredHazards": [
    {
      "hazardId": "<The hazard's id>",
      "name": "<What the hazard is>",
      "observationMode": "<FiberSaturated | TemporallyBoundedIncomplete>"
    }
  ],
  "formalSufficiencyAnalysis": {
    "proposition1Reference": "<The baseline section the argument cites>",
    "verdict": "<SUFFICIENT | GAPS>",
    "gaps": [
      "<string>"
    ]
  }
}
```

## Before review

- Every required field is present, or the type allows null and null is true.
- Every pinned reference names the current approved revision of its document; a newer upstream revision makes this document STALE.
- Hashes and signatures are copied from their producers (the lifecycle, the regression run, a signer). None is generated here.
- The document validates against its schema, and its JSON-LD form against the release shapes.
- An agent prepared it; a distinct human, or the named quorum, approves it (T15).
