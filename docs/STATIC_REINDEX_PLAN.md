# Static re-index of the full corpus (Machines#557)

**Status: PROPOSAL, phase 1 (offline). Nothing in the corpus has moved.**

The owner ordered the re-index on 2027-01-01, in place of the dynamic allocator, which was moved to V0.0.5 (RealityEngine_CI#1076). It covers the whole corpus plus energy-infrastructure, ai-governance-regime and threat-dynamics.

The band rule, the shared-cell dispositions and the migration record format freeze on **2027-01-08**. The corpus rewrite follows, from 01-08 to 01-14.

The planner is `scripts/static-reindex/plan.py`. It is deterministic: two runs give byte-identical output. It writes no machine file.

```bash
python3 scripts/static-reindex/plan.py                  # summary; exit 0 only when every check passes
python3 scripts/static-reindex/plan.py --json plan.json # bands, shared cells, the full cell map
```

## Today

- **Corpus:** 1,582 machines in 15 domains use 12,708 cells of [0, 20206).
- **Interleaving:** 13 of those domains interleave over [0, 16944). ai-governance-regime and threat-dynamics have their own bands, [19456, 20206).
- **Shared cells:** 195 cells are used by more than one domain. This cross-domain sharing causes the 21 verdict flips recorded on #557.
- **Energy-infrastructure** is a factory package of 188 machines. 187 are clones of `energy`, still at `energy`'s exact offsets, so loading both at once would collide. The 188th machine already sits in EI's planned band.
- **Region fields:** cell regions appear in **27 kinds of field**, 19,256 occurrences, not only `perceptualMapping`: interconnections, published buses, input compositions, write-backs, localAI resolvers, test-sequence expectations, ring-circuit lanes and MQTT inputs. Every one is rewritten through the same map.

## The proposed rule

1. **Fixed ranges keep their cells.** That covers:
   - the reserved bands: localaistack-integration [7440, 7952), mutation-notification [17408, 19456) and engine-clone-space [20480, 86016);
   - the service lanes [4200, 4344);
   - EI's native band [86016, 102400) (EI02).

   A machine region that touches a fixed range is **pinned whole**. Today that is three short runs beside the CareKit and HealthKit lanes ([4318, 4320), [4336, 4340), [4344, 4346)), used by composed health-personal regions that span a lane and its neighbours.
2. **One contiguous band per domain, first fit, in slug order.**
   - Each band's length is its used cells × 1.20, rounded up to a 64-cell block.
   - Each band starts on a block boundary at the lowest point that avoids every fixed range and every band already placed.
   - With 20% headroom every corpus band fits below 17408. With 25%, transportation lands above 102400, and the dense ISRE would grow about fivefold.
3. **Order is kept inside a band.** A domain's used cells map, in ascending old order, to consecutive new cells. Every region stays contiguous, and every overlap inside the domain is kept exactly.
4. **A cell shared across domains is split by default.** Each domain gets its own copy. A coupling declared in metadata is a bus candidate instead, and the owner decides it.
5. **Input compositions map through their `sourceDomain`.** A region inside an entry that names its `sourceDomain` (a PE input composition) is mapped through that domain's cells.
6. **Energy-infrastructure follows its own EI02 plan.** Seed machine *i*, in ascending (old input offset, name) order, takes 64-cell block *i*: input at +0 (32 cells) and output at +32 (16 cells). The machine already in the band keeps block 187. All 187 seeds fit their block, and no EI cell is shared between EI machines.

## The proposed bands

| Domain | Band | Cells | Used |
|---|---|---:|---:|
| `agriculture` | [0, 704) | 704 | 580 |
| `ai-governance-regime` | [704, 1152) | 448 | 363 |
| `ai-services` | [1152, 1344) | 192 | 134 |
| `built-space` | [1344, 2688) | 1344 | 1114 |
| `community-services` | [2688, 3776) | 1088 | 885 |
| `threat-dynamics` | [3776, 3968) | 192 | 143 |
| *(service lanes, pinned)* | [4200, 4346) | | |
| `data-center` | [4352, 4928) | 576 | 462 |
| `digital-logic` | [4928, 5504) | 576 | 474 |
| `health-personal` | [5504, 6144) | 640 | 496 |
| `health-services` | [6144, 7296) | 1152 | 920 |
| *(localaistack-integration)* | [7440, 7952) | | |
| `energy` | [8000, 10368) | 2368 | 1969 |
| `ifrs-accounting` | [10368, 13632) | 3264 | 2700 |
| `legal-services` | [13632, 14528) | 896 | 744 |
| `life-balance` | [14528, 15488) | 960 | 780 |
| `transportation` | [15488, 16896) | 1408 | 1130 |
| *(mutation-notification)* | [17408, 19456) | | |
| *(engine-clone-space)* | [20480, 86016) | | |
| `energy-infrastructure` | [86016, 102400) | 16384 | 187 seeds |

The corpus footprint goes from [0, 20206) to **[0, 16896)**. ai-governance-regime and threat-dynamics move down from above the mutation band into the gaps.

**Checks (the planner's exit status):**
- 0 non-contiguous regions;
- 0 cells used by two domains after the re-index;
- 0 EI block problems;
- **1 unmapped region:** a corpus defect, listed under the decisions below.

## The 195 shared cells

| Kind | Cells | Domain pairs | Readers | Proposal |
|---|---:|---|---:|---|
| **Declared coupling** (bus candidate) | 16 | agriculture → ai-services: cells [256, 272), the Yuma aqua → AI Power Efficiency chain, declared as `mqttIntegration` / `upstreamOutputRegion` | 5 | **Keep as a declared bus.** The readers map onto agriculture's cells, so the chain still feeds |
| **Undeclared write → read** | 159 | agriculture + digital-logic 42, community-services + transportation 32, data-center + digital-logic 26, community-services + health-services 16, community-services + health-services + life-balance 16, agriculture + ai-services 12, ai-services + health-personal 4, ai-services + health-personal + life-balance 4, digital-logic + health-personal 4, health-personal + life-balance 3 | 103 | **Split.** No interconnection or input composition declares them, so these are collisions from the interleaved layout. They are where the 21 verdict flips come from |
| **Input overlap only** | 20 | agriculture + digital-logic 12, data-center + digital-logic 4, digital-logic + health-personal 3, health-personal + life-balance 1 | | **Split.** Several domains read them and none writes them |

Declared cross-domain couplings through **PE input compositions** (`publishedDomainBus.inputComposition` with a `sourceDomain`) don't share cells. They are kept by rule 5 and need no decision.

## Decisions for the owner (by 01-07; freeze 01-08)

1. **The band rule above:** slug order, first fit, 64-cell blocks, 20% headroom.
2. **The Yuma chain [256, 272):** keep it as a declared bus (recommended), or split it, which breaks the chain.
3. **The 159 undeclared cells and the 20 input overlaps:** split them (recommended). Splitting changes the verdicts of the machines that read them, the 21 flips among them. The before/after report will name each one.
4. **EI at [86016, 102400) per EI02.** With EI loaded the dense space is 102,400 cells wide, about six times the corpus alone, because EI sits above the 64k clone band. The alternative is a compact EI band below 20480, but the free space there (about 1.9k cells in four gaps) doesn't hold EI's roughly 2.4k cells. EI02 is the EI holder's plan (Codex), so this is EI's decision with the owner.
5. **EI naming:** the 187 EI clones carry the same machine names as `energy`. They can coexist at separate cells, but machine names must also be unique across what one engine loads, so EI's `ENI` renaming (EI19) has to land before a universe loads both.
6. **A corpus defect to fix in the rewrite:** in `health-personal/PatientSafetyTransportInterconnect.json`, `inputSequences[].metadata.expectedOutputRegion` is 3827+4, but the machine's output is 7378+4. It's stale metadata, and the fix is to set it to the machine's own output before mapping.

## The "before" recording (done 2027-01-02)

- **Where and what:** the Mac Studio, all five voters, the full corpus loaded together under today's layout and the `0` seed.
- **Pins:** Machines `6336971`; CI `715f88f`; the engines at their `main` of 2027-01-02.
- **Shard:** `docs/static-reindex/corpus-full-before.json.gz`, sha256 `d16875dd…6031` uncompressed, recorded with `record-ces-contracts.py --corpus full`.

**Result: 1,582 machines, 0 disagreements, 5-of-5, over 79 steps.** 1,560 agreed with output and 22 agreed silent.

Each machine's stream was compared with its own domain shard, where the domain is recorded alone, over the steps both share. **135 machines commit something different when the whole corpus is loaded.** The list is in `docs/static-reindex/full-vs-domain-before.json`.

| Domain | Changed | Domain | Changed |
|---|---:|---|---:|
| health-services | 46 | life-balance | 11 |
| digital-logic | 29 | community-services | 10 |
| transportation | 23 | ai-services | 8 |
| agriculture | 4 | health-personal | 3 |
| data-center | 1 | | |

Every one is explained:
- **86** read a shared cell.
- **45** are downstream of one of those: their input is another changed machine's output.
- **2** write a shared cell.
- **2** (AI Hardware Resilience, AI Model Wellness) read cells 272–279, which localAIStack's own `ai_load_bridge` machine writes.

So localAI's machines write into corpus cells too, and the shared-cell census has to count them as a cell owner. **`plan.py` does not do that yet.**

Of the 115 machines that read a shared cell, 29 happen to commit the same stream either way.

**What the re-index must produce (recording R1):** these 135 machines commit their **isolated-domain** stream when the whole corpus is loaded. The exceptions are the declared Yuma bus, if the owner keeps it, and the localAI bridge, whose writes are by design. This is the measured form of "the 21 verdict flips". The #557 review counted verdicts; this counts committed streams.

## Verification through cesgen (owner, 2027-01-01)

The CES contract shards (`domains/ces-contract-registry.json`, with the shards in `RealityEngine_CI/config/ces-contracts/`) are the oracle for this re-index, and they need no mapping.
- A shard records, per machine name, what the machine committed at each step, projected onto its own output region. None of the 24 shards holds an absolute offset.
- Every scope is recorded alone (`isolated: true`).
- The recorder reads each output region from the corpus on disk, so it follows the new offsets unchanged.

1. **The "before" for the full corpus, recorded before the rewrite.** No scope loads the whole corpus together, which is exactly where the cross-domain collisions and the 21 flips happen. So a full-corpus scope is recorded under today's layout, on the Mac Studio, by 01-07, at a pinned Machines commit.

   It is kept as evidence and **not** added to `config/*-corpus.txt` on CI `main` yet. A new manifest stales this registry, and regression runs stop in `validate-machines` (scripts/CLAUDE.md, CI#877). The manifest and its shard land with the rewrite, with the registry regenerated in the same change.
2. **Recording R1: the re-index alone, under the `0` seed.**
   - The 15 domain shards and the 3 factory shards (energy-infrastructure, ai-governance-regime, threat-dynamics) must be **byte-identical in every machine's `committed` stream**. Each scope runs alone, so no cross-domain split can reach it, and any difference is a re-index defect.
   - In the cross-domain scopes (`corpus:*`, and the new full-corpus scope), the only allowed differences are machines that read a split cell. Each is named with its cells.
3. **Recording R2: the `-1` seed (RealityEngine_CI#1289), on top of R1.** Every difference from R1 is named with the unasserted cell that causes it. Keeping R1 and R2 apart keeps the re-index proof exact, and recording the domain scopes alone is cheap.
4. **Back-to-back merge.** The fingerprint hashes each machine file, and the rewrite touches nearly all of them, so every registered shard goes stale at once. `tests/contracts/ces_contract_registry_test.py` fails on a stale shard. The Machines rewrite PR (with the regenerated registry) and the CI PR with the re-recorded shards therefore merge back to back, so neither `main` fails in between.

## Next phases

| Dates | Phase |
|---|---|
| 01-02 to 01-07 | The census of consumers outside the corpus: about 90 files with absolute cells, in localAIStack, CI, localHealthkitBridge, Manager and localAssetStorageStack. The migration record format: old cell → new cell per domain, plus the pinned and fixed ranges, with a SHA-256 over its JCS form |
| 01-08 | Freeze |
| 01-08 to 01-14 | Rewrite the corpus from the frozen record (a generator, never by hand). Regenerate `region-allocation.json`, `semantic-bus-registry.json`, the OWL ABox regions and the corpus index. EI goes through its holder |
| 01-12 to 01-18 | Migrate the consumers through the record |
| 01-02 to 01-07 | The full-corpus "before" recording on the Mac Studio (see Verification) |
| 01-15 to 01-21 | Derived artifacts; recording R1 (re-index alone, `0` seed), then recording R2 (the `-1` seed, RealityEngine_CI#1289) |
| by 01-24 | The before/after report. After mapping through the record, every trajectory equals Codex's 2027-01-01 baseline, except the named split and seed changes |
