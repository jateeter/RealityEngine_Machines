# RealityEngine_Machines Guidance

Durable Energy Infrastructure handoff and portable evidence: [docs/handoffs/energy-infrastructure/README.md](docs/handoffs/energy-infrastructure/README.md).

Last reviewed: 2026-11-06

See `/Users/johnt/workspace/GitHub/CLAUDE.md` for the integrated application map. Update both this file and the root map when corpus ownership, schema contracts, or runtime test expectations change.

## Role

This repo is the canonical machine corpus and schema/test contract source for all RealityEngine implementations.

## Codebase Map

- `machines/`: canonical machine definitions — fully domain-organized, no files at the root (`tests/contracts/domain_organization_test.py` enforces this).
- `machines/core/`: reserved for cross-domain shared machines (currently empty).
- `machines/domains/<domain>/`: one directory per accepted manifest domain; a machine's `tagging.primaryDomain`/`metadata.category` must match its directory.
- `domains/`: domain organization/support files, including the generated `corpus-index.json` catalog (`npm run corpus-index:write` after corpus changes).
- `schemas/`: JSON schemas for machine and contract validation.
- `semantics/`: OWL semantic representation of machine behavior — `ontology/re-core.ttl` (TBox + action vocabulary) and generated `abox/<domain>/` Turtle files (`scripts/generate-owl.py`); see `docs/SEMANTIC_OWL_ROADMAP.md`.
- `triggers/`: trigger definitions consumed by runtime and PE workflows.
- `tests/contracts/`: schema/contract validation.
- `tests/smoke/`: lightweight corpus/runtime checks.
- `tests/integration/`: live RE/PE integration tests.
- `tests/e2e/`: corpus-to-runtime workflows.
- `scripts/`: validation, backfill, and maintenance tools.
- `docs/`: corpus and operational documentation.
- `scripts/approve-domain.sh test-run`: explicit TEST_ONLY approval workflow rehearsal with operator sign-off waiver, disposable local Git/forge/native fixtures and production evidence rejection guards; see `machine_factory/domains/ifrs-accounting/acceptance/test-workflow/`. It does not publish production admission.
- `domains/factory-domain-paths.json` maps canonical domain slugs to explicit factory folders through `scripts/factory_paths.py`; `plan`/`prepare` and deployment packaging preserve canonical runtime identity. See `docs/FACTORY_DOMAIN_PATHS.md`. Energy Infrastructure uses `energy-infrastructure` → `energyInfrastructure`; its factory identity/allocation plan is not domain admission.
- `scripts/approve-domain.sh package-deployment`, `deploy` and `publish-deployment`: freeze a factory runtime payload, perform the final verified copy into `machines/domains/<domain>/`, and version the merged deployment with an immutable receipt and Git tag. Residual factory assets stay active for extensions. TEST_ONLY cannot replace production acceptance.
- IFRS candidate: `machine_factory/domains/ifrs-accounting/` owns the document catalog, scoped synthetic accounting package, explicit document-handoff graph and accounting findings. `scripts/build-ifrs-workflow.py` reproduces routing metadata; document handoffs are a strict separate schema alternative to native buses and do not write vectors. `check-ifrs-accounting-readiness.py` enforces substantive admission separately from corpus validity. `tools/reporting_controls.py` supplies typed dividend, financing-reconciliation and supplier-finance draft content plus note-structure checks, called through the advisory control entrypoint; these never post or approve. Version 2-to-3 comparison material is outside the user-approved version 3 admission scope.
- Planned IFRS review extension: `docs/SOLID_DOKIELI_REVIEW_DECISION.md` records owner direction for dokieli, CSS as the primary document-process integration point, and per-asset Review Machine instantiation. `machine_factory/domains/ifrs-accounting/review-machines/` contains proposed binding mechanics and a design-only schema/example, not deployed native contracts.

## Key Commands

```bash
npm run validate
npm run validate:strict
npm run semantic-buses:inventory
npm run test:contracts
npm run test:smoke
npm run test:integration
npm run test:e2e
```

## Runtime Contract

- Multi-engine tests should use `RE_REGISTRY_URL` when available.
- Single-engine tests should use explicit `RE_BASE_URL` and `PE_BASE_URL`.
- Machine ID, schema, trigger, and PE source expectations are cross-repo contracts.
- `domains/region-allocation.json` is the generated universal-vector region allocation (reserved provider bands, cross-service PE source lanes, inter-domain bus lanes, frozen output-overlap baseline); regenerate with `npm run region-allocation:write` and let `tests/contracts/region_allocation_test.py` gate drift.
- **Cloneable machines** (localAssetStorageStack#8). Engines recognise cloneable machines when they load the corpus, by the rule in `RealityEngine_CI/SURFACE_SPEC.md` (RealityEngine_CI#713); nothing is written into machine files, and a machine opts out only with `metadata.cloneable: false`. An engine clones one once per dispatch envelope into a 64-cell block of the clone band, laid out in four uniform 16-cell quarters (input, output, fanout, bus; the nest layout, allocated at instantiation and held until recycle), and recycles it when the agentic action completes. `domains/clone-space.json` records the block, the 4 bus cells, the band (reserved range `engine-clone-space` in `domains/domain-registry.json`) and the run-time bound on active clones. `npm run cloneable:report` shows which machines qualify and the near-misses; `scripts/cloneable_machines.py --check` (in `validate-corpus.sh`) checks the clone space against its reserved range. The report is for authors; the voting engines' agreement in regression is the authority.
- On-disk machine addressing is path-aware: every engine's `GET /api/machines/json/list` enumerates the corpus recursively and reports `relFile` (path relative to the machines root); `GET /api/machines/json/:name` accepts a basename and falls back to a recursive search, so corpus filenames must stay globally unique (`tests/integration/machine-json-listing.spec.ts` enforces both).
- Name uniqueness is scope-relative, and the scopes are the contract
  (`tests/contracts/name_uniqueness_test.py`, #68): every **CES name is unique
  within its machine**, every **machine is unique within its domain**, and every
  **domain is unique within the universe** — including its `codePrefixes`, since
  a prefix claimed by two domains makes machine codes ambiguous. The same
  sequence id across different machines is fine and is used (`rs-set-sequence`
  appears in three flip-flops); within one machine it collapses two OWL
  individuals onto one IRI, which is the failure #65 fixed for trigger rules.
  Machine file stems are additionally **globally** unique — stronger than the
  policy, and required because `GET /api/machines/json/:name` resolves a bare
  basename. Names are the MVP identity mechanism; UUIDs are the intended
  direction.
- The cesgen registry, `domains/ces-contract-registry.json`, records which CES output-stream contract shards exist — one per domain, one per configured test-environment corpus — and whether each still describes the corpus it was recorded against. Regenerate with `npm run ces-contracts:write`; `npm run ces-contracts:status` prints the summary. The shards themselves live in `../RealityEngine_CI/config/ces-contracts/` and are recorded from a live 3-of-3 quorum by `RealityEngine_CI/scripts/record-ces-contracts.py` (`record-ces-contract-shards.sh` was retired 2026-09-14, RealityEngine_CI#376) — this repo owns the corpus, not the runtimes.
- Adding, changing or removing a machine makes every shard covering it stale, and `tests/contracts/ces_contract_registry_test.py` fails naming the machines that moved. `unrecorded` is a tracked gap and does not fail; `stale` is a shard asserting something no longer true and does.
- `domains/domain-manifest.json` is the authoritative domain inventory; recursive corpus counts must match `currentMachineCount`, and unmanifested domains are validation failures.
- A new accepted domain also needs a localAI machine: `localAIStack`'s `scripts/generate_domain_machines.py` generates `localai/<domain>_baseline` for every accepted domain in this manifest, and its CI (`--check`) fails until it has been run for the new one. Those machines are contracted there (`localAIStack/docs/MACHINE_CONTRACT.md` §3), inside the `localaistack-integration` reserved band; do not restate that here (RealityEngine_Machines#219).
- **Every CES of a machine is a regular expression over the machine's one input alphabet and one output alphabet**: in force since the start of this codebase (May 2026), written down 2026-12-10. That is the only requirement; a don't care is the element `{"value": -1}` (no `threshold`, no `comparatorType`; `-1` is never a letter or an output value), not a member of the alphabet, which the matcher accepts for any value before any comparator; the schema enforces the form (`schemas/examples/machines/`). The ISRE is the composition of all machines' input alphabets, which may overlap. The normative statement is `RealityEngine_CI/SURFACE_SPEC.md`, "Machine ingestion" → "A machine's alphabets". Every machine already declares its alphabets: each critical event's `elements` is a vector with one value per cell of the input region (`perceptualMapping.input.length` values), and the input alphabet is the set of those vectors; likewise each `outputEvents` vector has one value per cell of the output region, and the output alphabet is the set of those; `bitsPerElement` is the cell's quantization depth and bounds the alphabet (binary, ternary or wider). What the rule asks of this corpus, and where the corpus stands, is `docs/MACHINE_ALPHABETS.md`. The theory is `RealityEngine_CI/MACHINE_CONCEPT.md` §1.
- **Adding a domain** follows a specified protocol — `RealityEngine_CI/MACHINE_CONCEPT.md` §9. It is the canonical statement of what a domain must supply (at least one machine, a manifest entry with non-colliding `codePrefixes`, a region allocation), what acceptance validates (semantic integrity, machine definitions, interconnectivity, arbitration), and when a domain must extend the regression corpus rather than relying on the standard-deployment twelve. `scripts/validate-corpus.sh` is the gate; a domain's `status` stays non-`accepted` until it passes. Do not restate the protocol here.
- `domains/semantic-bus-registry.json` is the authoritative semantic-bus inventory; refresh it with `npm run semantic-buses:write` when semantic published buses change.
- Do not treat stale generated expectations as truth when the live instance registry or the engines' own endpoints disagree.
- **Quorum is 5-of-5** (`RealityEngine_CI/docs/QUORUM_CONTRACT.md` v2.0): C++, LSP, Scala, Rust and Go vote since 2026-12-09 (owner, RealityEngine_CI#839); Manager's TypeScript PE is the one follower. The set is written once per language here: `scripts/voting_set.py` and `tests/support/voting-set.ts`, copies of `RealityEngine_CI/scripts/lib/voting_set.py`. A quorum spec imports `VOTERS` and never writes the list out; `tests/contracts/voting_set_test.py` enforces both.

## LSP Support

Use JSON schema support for machine/config files, TypeScript language server for scripts/tests, Bash language server for shell scripts, and markdown LSP for docs.

## Editing Rules

- Keep machine changes schema-valid and contract-tested.
- Avoid changing generated/backfilled corpus data without documenting the reason.
- When tests depend on live services, record which RE/PE endpoint source was used.

## One CES, one regular expression (owner rule, 2026-10-05, without exception)

- Each CES in a machine reflects exactly one regular expression of its own; no two CESs of one machine share a pattern.
- Two CESs with the same pattern are competing regular expressions: one declared output becomes unreachable, and every engine agrees on the merge that wins instead, so the corpus defect reads as engine behaviour (#165 found seven).
- The fix is always to give the competitor its own distinct pattern, consistent with the machine's own family scheme, and to update its input sequence to exercise it. It is never a merge, an exception or a baseline.
- `scripts/check-one-ces-one-pattern.py --check`, run by `validate-corpus.sh`, enforces it. It also fails two input sequences that present the same events but expect different outputs.

## Standing rules

The standing rules are in
`../RealityEngine_CI/docs/ENGINEERING_CONTRACT.md`, which is
authoritative. They are not listed or summarised here, so this file never
falls behind the contract. Read it before changing anything here.
