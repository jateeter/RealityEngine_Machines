# Consumer census (Machines#557), 2027-01-02

This lists the files **outside this repository** that name a corpus cell the re-index moves.
- **Scope:** every sibling repository at `origin/main` as of 2027-01-02.
- **Method:** `scripts/static-reindex/consumer_census.py` finds every `{offset, length}` region and every `[lo:hi]` slice literal, then keeps those that land on a cell the plan moves.
- **Not counted:** cells in a fixed range (the service lanes [4200, 4346), localaistack-integration [7440, 7952), the mutation and clone bands, EI02) don't move, so they aren't counted. This is why localAI's health slots `[7600:7632]`, its roll-up `[7574:7578]` and the HealthKit/CareKit lanes need **no** migration.

The raw scan finds 2,056 files; curated, **about 55 files need a change**. The rest are:
- synthetic unit-test regions at small offsets that fall on agriculture's cells only by coincidence;
- history in comments;
- generated output;
- frozen evidence.

## 1. Live: migrate through the record (about 35 files)

| Repository | File | What it holds |
|---|---|---|
| RealityEngine_CI | `config/integrations.example.json` | **The big one:** 399 PE source regions (MQTT, OpenClaw, localAI, HealthKit, BACnet). The `integrations.json` generated from it follows |
| RealityEngine_CI | `config/arbiter-contributions.json`, `scripts/regression-arbiter.py` | The arbiter fixture's peer region, 16936 to 16941 |
| RealityEngine_CI | `config/extension-corpus.json` (the `.txt` is generated from it) | Candidate regions for ai-governance-regime and threat-dynamics (19456+) |
| RealityEngine_CI | `scripts/tests/test-mqtt-parity.sh`, `test-parity-source-census.sh`, `test-parity-identity.sh`, `scripts/regression-clone-composition.py`, `scripts/tests/fixtures/clone-composition-machine.json` | Source regions and clone fixtures on corpus cells (40–44, 52, 100–116). **Check each:** some may be synthetic |
| RealityEngine_CI | `scripts/audit-docs.sh` | One transportation cell (3295) |
| RealityEngine_CPP, RealityEngine_Scala | `config/mqtt-mappings.yuma-agriculture.json` | The Yuma MQTT mapping onto agriculture's cells |
| RealityEngine_Scala | `perception-engine/.../api/PerceptionRoutes.scala` | **The same Yuma mapping, built into code** as the default catalog. This is code, not config |
| RealityEngine_CPP | `tests/e2e_services.sh`, `tests/fixtures/cesgen_deprecation_rs_flipflop.json` | Corpus cells in the e2e and cesgen fixtures (492, 4600–4808, 14297, 14312) |
| RealityEngine_CPP, RealityEngine_LSP, RealityEngine_Scala | `tests/e2e_healthkit_spezi.sh` | Lane cells (fixed), plus 4350–4354 just past the last lane. **Check:** pinned or moving |
| RealityEngine_LSP | `tests/core-tests.lisp`, `tests/oracle-parity-tests.lisp` | Corpus cells 3960 and 13031 |
| RealityEngine_Scala | `MachineCorpusSpec.scala`, `CesgenOraclesParitySpec.scala` | Corpus cells 14127, 14157 and 13031 |
| RealityEngine_Rust | `src/lib.rs` (a test) | The arbiter fixture's 16940/16944 |
| RealityEngine_Manager | `visualizer/frontend/.../__tests__/machineDomains.test.ts` | Agriculture's cells 200 and 208 |
| localAIStack | `data/machines/ai_load_bridge.json` | **Writes ai-services' input, 272–279**, and reads agriculture's Yuma cells, 256+. This accounts for 2 of the 135 co-load changes |
| localAIStack | `services/api/core/reality_bridge.py`, `services/api/core/patient_wellness_bridge.py`, `scripts/check_machine_regions.py` | Corpus cells: 256/272/276 (ai-services), and 1955/3931/3941 (life-balance, health-personal) |
| localAIStack | `services/api/tests/test_machine_prose_offsets.py`, `test_reality_bridge.py`, `tests/e2e/test_health_pipeline.py` | The same cells in tests, and 186 |
| localOpenClawStack | `machine-behaviors/pe-integration/patient_safety_transport_openclaw_transform.json`, `machine-behaviors/tests/run_corpus_tests.py`, `run_tests.py` | Corpus regions in the transform and its tests |

## 2. Generated: regenerate after the rewrite, never edit

| Repository | What | How |
|---|---|---|
| localOpenClawStack | **1,578 agent files** under `machine-behaviors/` (the OCS agent INDEX) | Its generator, after the corpus rewrite. This is a derived artifact already on the list |
| RealityEngine_CI | `docs/EXAMPLE_DOMAIN_COMPENDIUM.md` (7,573 regions) | Rendered from the corpus. **Check:** whether it's generated or hand-kept |
| RealityEngine_CI | `config/extension-corpus.txt` | `scripts/write-extension-corpus.py` |
| RealityEngine_CI | `config/ces-contracts/*` | Recordings R1 and R2 (shards hold no offsets) |
| this repo | `domains/*.json` registries, OWL ABox, `corpus-index.json` | The rewrite's own generators |

## 3. Docs: update by hand, or mark as history (about 20 files)

- **Normative, so update:**
  - CI: `SURFACE_SPEC.md` (228, 3910, 14364, 16920), `MACHINE_CONCEPT.md` (64/68), `docs/ARBITER_CONTRACT.md`;
  - localAIStack: `docs/MACHINE_CONTRACT.md`, `CLAUDE.md`, and the 272 reference in the root map;
  - localHealthkitBridge: `docs/INGEST_CONTRACT.md` (lanes only, so no change; confirm).
- **Descriptive:** update them or add a "cells before the re-index" note.
  - CI: `docs/DOMAIN_PERCEPTUAL_SPACE_REMAP.md`, `COMMUNITY_SERVICES_EXPANSION_MACHINES.md`, `BUILT_SPACE_WELL_MACHINES.md`, `TRANSPORTATION_FLEET_MACHINES.md`, `SEMANTIC_AUDIT_CONTRACT.md`, `PE_CATALOG_RETIREMENT.md`, and the comments in `config/regression-corpus.txt`;
  - CPP: `docs/E2E_TESTING.md`, `wiki/E2E-Testing.md`, `docs/LOCAL_AI_INTEGRATION.md`;
  - localAIStack: `HEALTH_INTEGRATION_ROADMAP.md`, `docs/PATIENT_WELLNESS_E2E.md`;
  - localHealthkitBridge: `ROADMAP.md`;
  - OpenClaw: `machine-behaviors/*.md`.

## 4. No change

- **Comments that record history**, giving the cells of a past incident:
  - CPP: `vector_aggregator.hpp`, `perception_engine_server.cpp`, `reality.cpp`;
  - LSP: `perception.lisp`, `reality-service.lisp`, `vector-aggregator.lisp`;
  - Scala: `VectorAggregator.scala`, `Routes.scala`, `PerceptionEngine.scala`;
  - CI: `ces_seed_drive.py`, `corpus-dimension.sh`.

  They are true as history. The record could add a one-line "cells before the re-index" note, which is optional.
- **Synthetic unit-test regions** (all offsets under 64, not corpus machines): about 60 test files across CPP, Scala, Rust, Go and Manager. **The engines have no live dependency on corpus offsets**, apart from Scala's built-in Yuma catalog and Rust's one arbiter test above.
- **Frozen evidence:** 330 files under `RealityEngine_CI/docs/handoffs/` (EI MQTT and shared-source qualification). These are records of runs on the old layout and stay as they are. Reading them in new coordinates goes through the migration record.

## Corrections to the plan

- **Plan:** "about 90 consumer files". **Census:** about 35 live files, 20 docs, plus the OpenClaw agents to regenerate.
- **Plan:** "localAIStack (48)". **Census:** 48 overcounts. Its health slots and roll-up sit in the fixed localaistack-integration band. About 10 files move, around `ai_load_bridge` and the two bridges.
- **Plan:** "localHealthkitBridge (6)". **Census:** the ingest lanes are fixed, so only ROADMAP prose moves.
- **Plan:** "no engine code depends on offsets". **Census:** nearly true. Two exceptions:
  - **Scala's PE builds in the Yuma mapping.** It should read the config file, as CPP does.
  - **Rust has one arbiter test.**
- **New:** localAIStack's own machines (`data/machines/`) write corpus cells, so `plan.py` has to count them as a cell owner.
