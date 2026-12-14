# AI governance regime package status

Factory lifecycle: **CANDIDATES_BUILT_NOT_ADMITTED**. Package `0.2.0`. The 18
candidate machines are in this package's `machines/`. Nothing is under the
repository's `machines/domains/`, and no runtime file is changed.

This domain is the proof of workflow for new domain production
(GOV-SD-02). The table is the workflow. Each step records what it consumed,
what it produced and how it was verified, so a later domain can follow the
same path. Directories appear when their step produces content
(GOV-SD-03).

| # | Step | Produces (ifrs-accounting equivalent) | State |
|---|---|---|---|
| 1 | Intake: receive, preserve, index, review | `intake/`, `admission-source-manifest.json`, `REVIEW_QUEUE.md`, `tools/verify_package.py` | **done** 2026-11-20; addenda taken in 2026-11-28 (GOV-R22, GOV-R34) and 2026-12-13 (`reality_engine_domain_lifecycle_ai_governance_regime.md`) |
| 2 | Scope: owner decisions on R02, R04, R06–R09 | `scope-decisions.json` entries | **decided** 2026-11-25 (GOV-SD-04/05, 09–17); amendments approved (GOV-SD-17, R14 closed); new baseline from v0.0.3 pending (GOV-R29) |
| 3 | Sources: pin the baseline and each in-scope framework edition; extract controls | `source-requirements.json`, `source-reference-map.json`, milestone scope, simulated Sources | **built** 2026-12-14: baseline V0.19 pinned (GOV-SD-18); 154 simulations in `governance-sources.json` (GOV-SD-16); 7 in-scope / 6 out-of-scope frameworks, 24 controls (GOV-R28 crosswalk corrected), 37 signals + 16 completion Sources staged by milestone (`M0`/`M1`/`M2`) in `source-requirements.json` and 18 machines mapped in `source-reference-map.json` |
| 4 | Asset catalog: governance document types, fields, owners, dependencies | `document-asset-catalog.json`, `document-dependencies.json`, `templates/` | **built** 2026-11-28: 21 asset types and 24 dependencies; 21 schemas (contract 0.1.0, GOV-SD-29), 21 templates (0.1), release-v0.0.3 shapes (`releases/v0.0.3/`). GOV-R35 and GOV-R36 closed (GOV-SD-30, -31); near-miss triage writes proven rule sets only (GOV-SD-32); no grant pending |
| 5 | Machine conversion: canonical candidate files | `machines/*.json` here, `machine-import-manifest.json`, `semantic-amendments.json` | **built** 2026-11-21; copied to `machines/domains/` at admission |
| 6 | Families and runbooks: one accountable family per workflow | `families/`, `runbooks/` | **built** 2026-12-14: 7 accountable families (`W1`–`W7`), 7 operational runbooks, and `runbook-resolution.json` covering all 7 workflows, 18 machines, 16 agents and 21 asset types |
| 7 | Agent candidates and the workflow contract | `agent-candidates/`, `agentic-workflow-contract.json`, `governance-sources.json` | **built** 2026-11-21: 16 neutral behaviors, W1–W7, 38 Sources |
| 8 | Acceptance: synthetic cases, positive/negative/boundary | `acceptance/acceptance-cases.json`, `acceptance/contract-fixtures/`, `acceptance/live-run-*.json` | **synthetic suite built** 2026-12-14 (39 cases covering all 18 machines, W1–W7, 5-of-5 parity, DWELL=2, DEBOUNCE=3, T15/T16, Art. 50/73, published lanes; 33 contract fixtures); live 5-of-5 TLS extension-corpus re-run at relocated band `[19456:19925]` pending |
| 9 | Admission: `scripts/approve-domain.sh plan`, then `prepare` | `domains/approvals/ai-governance-regime/...` | open |
| 10 | Deployment | `deployments/`, `DEPLOYMENT.md` | open |

## Step 1 record (intake)

- **Consumed:** 14 files the owner placed in
  `machine_factory/domains/AIGovernanceRegime/` on 2026-11-20.
- **Produced:** this layout, the source manifest (received name → path,
  sha256), the import manifest, the scope decisions, the review queue
  (GOV-R01–R10) and the verifier.
- **Changed:** names and locations only. The directory takes the canonical
  domain id, matching `ifrs-accounting`.
- **Verified:** `python3 tools/verify_package.py` passes: 14 received files
  unchanged, every JSON file parses, and the corpora are consistent (312 and
  315 unique ids, counts as stated, 315 ⊇ 312).
- **Not done:** no schema validation, no engine run, no semantic review of the
  governance content beyond the queue.
- **Added 2026-11-28:** three files the owner placed in `intake/` on
  2026-11-27, kept byte-for-byte under canonical names and listed in the
  source manifest: the evidence-pack schemas
  (`AUDITOR-EVIDENCE-PACK-SCHEMAS.md`, GOV-R34), the parity deep dive
  (`ORGANIZATIONAL-GOVERNANCE-PARITY-DEEP-DIVE.md`) and the wrapper
  document's second edition (`ORGANIZATIONAL-WRAPPER-MACHINE-V2.md`); the last
  two are reviewed in GOV-R22's addendum. `tools/verify_package.py` passes.

## Step 4 record (asset catalog, 2026-11-28)

- **Consumed:**
  - the received SHACL shapes (`schemas/governance-asset-shapes.shacl.ttl`);
  - the draft evidence-pack schemas, as input only (GOV-SD-27);
  - the SoA template;
  - CONNECTED_WORKFLOW.md §2 and the 16 agent behaviors;
  - `governance-sources.json`;
  - the lifecycle's document states (localAssetStorageStack
    `lifecycle/src/frames.js`, `cb2c4bb`).
- **Produced** by `tools/build_asset_catalog.py`:
  - `document-asset-catalog.json`: 20 asset types across W1–W6 (21 since GOV-SD-32). Each has its
    producer (machine and agent, or the lifecycle, or the regression
    harness), its approval, its storage, its required fields with where each
    came from, its completion Source and its planned schema (path and
    `$id`, GOV-SD-25). The three pieces of agent work that write no document
    are listed under `notAssets`, and the lifecycle's frame under
    `frameContracts`.
  - `document-dependencies.json`: 21 edges, acyclic (24 since GOV-SD-32). A new upstream revision
    makes its downstream STALE.
- **Design choices** (open to review):
  - The SHACL shapes and the draft each model one dossier. The catalog splits
    it into four approved parts: task sufficiency, ISO/IEC 42005 impact
    assessment, FRIA and bias audit. The dossier assembles them. The split
    follows the Sources: each part closes its own document workflow
    (`comp_iso42005_signed`, `comp_eu_fria_signed`, `comp_bias_audit_signed`).
  - A primary type requires the union of what its SHACL shape and its draft
    schema require (GOV-R37).
  - The crosswalk refs are recorded as received and marked unpinned
    (GOV-R07, GOV-R28).
- **Verified:** `python3 tools/verify_assets.py` passes. The catalog is
  reproducible, every agent maps to a type or to `notAssets`, every SHACL
  target class and draft schema is covered, no contract field is dropped, the
  graph is acyclic, pod assets use the lifecycle's states, Sources exist, and
  the planned `$id` values are unique and unversioned. Five deliberate
  mutations were each caught: a dropped field, a cycle, a versioned `$id`, a
  hand-edited catalog and an unmapped agent.
- **Not done:**
  - the JSON Schemas themselves (GOV-SD-27);
  - templates beyond the received SoA;
  - moving the `re:` prefix in the SHACL shapes and SPECIFICATION.md off
    `…/v0.18#`;
  - GOV-R35–R37;
  - no document instance is validated.

## Step 4 contracts, templates and release shapes (2026-11-28)

- **Decided:** GOV-SD-28 (the lifecycle writes the egress log, off the
  release path) and GOV-SD-29 (GOV-R37 settled: ten rules, and a `settled`
  record for every received field the contracts do not require).
- **Produced** by `tools/build_contracts.py` from `tools/governance_contracts.py`:
  - `schemas/governance-common.schema.json` and 20 contract schemas
    (`schemas/<slug>.schema.json`): draft 2020-12, `$id` under
    `https://opencommons.org/schemas/reality-engine/`, `schemaVersion` 0.1.0.
    The parts of the received drafts that hold were kept. The rest was
    corrected against the workspace and V0.19:
    - the lifecycle's receipt, hash and id forms;
    - the instance clock's form;
    - three voters, plus followers that must agree (CI#842);
    - no pass-only constants, no fixed Art. 73 deadline, no cell numbers in
      field names.
  - `releases/v0.0.3/governance-asset-shapes.ttl`: the SHACL shapes
    instantiated for release-v0.0.3, generated from the schemas. The
    namespace is `https://opencommons.org/ns/reality-engine#`, and the
    release constants are fields of the shapes graph. Five SPARQL rules cover
    what JSON Schema cannot express. The keyring diversity rule is fixed: the
    received rule flagged a keyring only when all three org units were
    missing.
  - `releases/v0.0.3/baseline-verification.json`: the 20 items of the
    received V0.18 shapes. Each records what V0.19 says, with the 12
    citations re-checked in both baselines, and what the release does with
    it. Four constants had no baseline source: 86016 follows from the clone
    space, `[0:17087]` was wrong (the corpus ends at 16944), the 4-hour TTL
    comes from the hardening rules, and the 60 s floor had no source and was
    dropped.
  - 20 templates, `templates/<slug>.md`, version 0.1: front matter naming the
    schema, who produces and approves the document, a field table, a skeleton
    and a pre-review checklist. The received SoA template stays as received.
  - `acceptance/contract-fixtures/`: 20 valid and 11 invalid synthetic
    instances. Each invalid one is marked as rejected by the schema, the
    shapes or both. Their signatures and hashes verify nothing.
- **Verified:**
  - `python3 tools/verify_contracts.py` passes:
    - the files are reproducible;
    - all 21 schemas compile under Ajv strict mode;
    - all 20 valid fixtures pass, and all 11 invalid ones are rejected by the
      layer they are marked for;
    - the 12 citations are present in both baselines;
    - the release fields are set, and every template is version 0.1.
  - With `RE_SHACL_PYTHON` pointing at an interpreter that has `pyshacl`,
    31 of 31 fixtures behave as expected under the release shapes. Without
    one, the shapes run is reported as SKIPPED.
  - Five deliberate mutations were each caught: the T15 rule dropped, the
    TTL loosened, a schema hand-edited, a false baseline claim, and a
    versioned namespace.
- **Not done:**
  - the lifecycle's egress append (GOV-SD-28);
  - GOV-R35's two remaining writers and GOV-R36;
  - no document produced by a live workflow is validated;
  - SPECIFICATION.md still uses the `…/v0.18#` namespace, which is fixed
    when the document is next revised.

## Writers and frames (2026-11-28, GOV-SD-30, GOV-SD-31)

- **Granted:** `pod.write`, with the frame's `pod:write` scope, to the
  quorum-bundle assembler (QUORUM-LEDGER) and the break-glass coordinator
  (EMERGENCY-EPOCH-RECORD). Both are in `tools/build_machines.py`; the
  behaviors and machine action text are regenerated.
- **Every workflow in a frame:**
  - W3 opens one per breach or backlog episode, and W7 records in the W1
    renewal frame it opens.
  - The four W3/W7 agents gain `frame.read` and `frame.return.write`.
  - The W3 documents are the frame's return.
  - The workflow contract carries both rules.
- **Enforced** by `tools/verify_assets.py`:
  - writers both ways;
  - every workflow framed, and every agent dispatched with its frame's
    scopes.
- **Pending:** one grant, near-miss triage → CANDIDATE-RULE-SET, reported by
  name on every run. Made the same day, scoped to proven sets (GOV-SD-32,
  below).
- **Verified:**
  - all package gates pass;
  - the agent behaviors validate against `schemas/agent-behavior.schema.json`;
  - three mutations were each caught: a revoked grant, a stray grant, and an
    unframed W3.
- **Not done:**
  - the lifecycle opening episode frames for fixtures;
  - Manager's dispatcher carrying a frame capability to a CES-triggered agent;
  - the pending grant (made: GOV-SD-32).

## Proven rule sets (2026-11-28, GOV-SD-32)

- **Owner:** near-miss triage gets `pod.write` for proven rule sets;
  provisional sets are not memorialized in the PODs. The meaning of proven
  below (replay passed, parity holds, before the quorum signs) was confirmed
  by the owner on 2026-11-29.
- **Two types:**
  - CANDIDATE-RULE-SET is the provisional set, now a frame return. W2's
    replay and parity run on it from the frame.
  - PROVEN-RULE-SET is new: the POD document, written by the triage agent
    once the replay is REPLAY_PASS and the parity certificate holds. It
    carries their references and the provisional set's frame return. The
    `proven-same-bytes` shape fails a proven set whose bytes are not the
    ones the replay proved.
- **The quorum signs the proven set:** QUORUM-LEDGER's `candidateBundleUri`
  points at it.
- **Granted:** `pod.write` and `pod:write` to `aigov-near-miss-triage`; no
  grant is pending.
- **Counts:** 21 asset types, 24 edges, 21 schemas and templates, 21 valid
  and 12 invalid fixtures, 33 of 33 under the release shapes.
- **Enforced** by `tools/verify_assets.py` (rule `proven`). Three mutations
  were each caught: the provisional set stored in the POD, the quorum signing
  the provisional set, and the grant revoked.
- **Not done:** dispatching the triage agent into the W2 frame after parity,
  to write the proven set (dispatcher work, as for GOV-SD-31).

## Step 5 record (machine conversion)

- **Consumed:** SPECIFICATION.md §4.3 (M-GOV-01–14) and
  HARDENING_TRANSITION_RULES.md (M-GOV-15–17, hardened M-GOV-01 and -06), plus
  owner decisions GOV-SD-04, -05 and -06. The intake corpora were not used for
  behavior.
- **Produced:** `tools/build_machines.py`, which writes `machines/`:
  - 17 governance machines and the GOV00 verdict aggregator;
  - 143 CESs, each one regular expression; the expression is in
    `sequences[].metadata.regularExpression`;
  - 106 fixtures;
  - 11 cloneable templates and 7 fixtures (the aggregator included).

  `semantic-amendments.json` records the 12 resolutions of the
  specification.
- **Layout:** band `[16960:17439]`:
  - machine inputs `[16960:17231]`, 16 cells each;
  - machine outputs `[17232:17367]`, 8 each: halt, revoke, permit, incident,
    parked, approach, latch, rework;
  - aggregator input `[17368:17435]`;
  - domain verdicts `[17436:17439]`.
- **Verified:** `python3 tools/verify_machines.py` passes:
  - schema-valid against `schemas/machine.schema.json`, through Ajv, as
    `validate-schemas.mjs` validates;
  - `check-one-ces-one-pattern.py`: 0 violations;
  - `cloneable_machines.py`'s rule: every template cloneable, nothing else;
  - one initial and one terminal event per CES;
  - no region overlap, and clear of the corpus (ends at 16944) and the clone
    space (20480);
  - unique filenames, and the `GOV` prefix is free;
  - a reproducible build;
  - every fixture replays under SURFACE_SPEC's transition rule.
- **Not done:**
  - no engine has loaded these machines;
  - no 3-of-3 trajectory comparison (GOV-R12);
  - the multi-valued watchdogs need an extension corpus (GOV-R11);
  - the amendments need owner review (GOV-R14; approved 2026-11-25, GOV-SD-17).

## 0.2.0 record (connected rebuild)

- **Consumed:** CONNECTED_WORKFLOW.md, and owner decisions GOV-SD-07 (every
  workflow and Source in v1) and GOV-SD-08 (runtime-neutral agents).
- **Produced** by `tools/build_machines.py`:
  - 18 machines with 141 CESs: 79 of one event, 52 of two, 10 of three;
  - 145 fixtures;
  - 16 agent behaviors (`agent-candidates/ai-governance-regime/`);
  - `governance-sources.json`;
  - `agentic-workflow-contract.json`.

  It also adds `schemas/agent-behavior.schema.json` at the repository root,
  the runtime-neutral agent contract.
- **What changed from 0.1.0:**
  - templates reserve the lifecycle lanes in cells 2–7;
  - every agent step is a chain: requested, then completed or failed;
  - approvals need a dwell on a rendered diff;
  - watchdogs trip on a sustained breach and release only after their
    agent's triage;
  - templates no longer publish on the bus, and GOV00 folds fixtures only;
  - every template and five fixtures carry an `agentBinding` with a
    completion Source;
  - the band is `[16960:17429]`, with 10-element outputs, adding
    AGENT_REQUESTED and OVERDUE.
- **Verified:** `tools/verify_machines.py` passes:
  - schema-valid machines and behaviors;
  - one pattern per CES;
  - 11 templates cloneable;
  - lanes on every template, no template bus edges;
  - every agent trigger is a real CES, and every completion lane is inside
    its input;
  - regions clear;
  - a reproducible build;
  - 145 fixtures replay.

  In localOpenClawStack, `tests/run_runtime_tests.py` renders all 16
  behaviors for OpenClaw (valid OC agent specs) and for ACP (session-scoped
  frame servers).
- **Not done:** GOV-R11, R12, R19, R20 and R21; no engine run.

## Step 2 record (scope, 2026-11-25)

- **Consumed:** the owner's review of the received hardening workplan against
  NIST SP 2400-102e2026 (initial public draft), and a second received document,
  `organizational-wrapper-governance-machine.md`.
- **Decided:**
  - GOV-SD-09: the scope stays the 18 machines;
  - GOV-SD-10: threat classification and observation are a peer domain,
    threat-dynamics;
  - GOV-SD-11: observe vs decide; three Sources come from threat-dynamics;
  - GOV-SD-12: one shared extension corpus for both domains;
  - GOV-SD-13: approval quorum vs engine quorum (closes R06);
  - GOV-SD-14: framework alignment on the ifrs pattern, scoped per milestone
    (R07);
  - GOV-SD-15: the baseline is V0.18, NIST terminology revision (closes R08);
  - GOV-SD-16: inputs are simulated Sources through the ISRE until producers
    exist; producers are staged by milestone (R09).
- **Produced:**
  - the wrapper document intaken byte-for-byte as
    `intake/ORGANIZATIONAL-WRAPPER-MACHINE.md` (GOV-R22);
  - `producerDomain: threat-dynamics` on `gate_redteam_pass`,
    `mon_canary_drift_score` and `mon_xdomain_mu_agg` in
    `governance-sources.json` (GOV-R23);
  - GOV-SD-05's band corrected to `[16960:17429]`;
  - GOV-R03 closed, GOV-R11 decided, GOV-R14's count corrected to 22.
- **The received workplan against this scope.** RESOLUTION_WORKPLAN.md stays
  as received. Read it with this mapping:

  | Workplan says | In this package |
  |---|---|
  | 315 machines, M-GOV-01..315; 1,867 corpus machines | 18 machines, GOV00–GOV17 (GOV-SD-04, GOV-SD-09) |
  | band `[16960:17087]`, hardened cells 16987–16991 | per-machine regions in `[16960:17429]`; the cell numbers are `inputSemantics` labels (GOV-SD-05) |
  | M-GOV-15 / 16 / 17 | GOV15 break-glass, GOV16 cross-domain delegation cap, GOV17 quorum key revocation |
  | outputs at 17056–17059 | each machine's 10-element output; the domain verdicts are GOV00's output |
  | "C++, Scala, and Lisp voting runtimes" | the quorum contract's C++, LSP and Scala, 3-of-3 |
  | AgentDojo gate, canary probe, cross-domain μ aggregate | produced by threat-dynamics, consumed here (GOV-SD-11) |
  | 100% pass-set equality, `p99 <= 820 ns` | designed, not measured (GOV-R09) |
  | weeks 1–8 | no calendar; the order of the gaps is kept |

- **Verified:** `python3 tools/verify_package.py` and
  `python3 tools/verify_machines.py` pass (see the PR).
- **Also produced:** the baseline intaken byte-for-byte as
  `intake/BASELINE-V0.18-NIST.md`; the 19 November edition the received
  documents cite is recorded by sha256 only.
- **Not done:** the threat-dynamics package itself; the milestone scope and the
  simulated-Source definitions (step 3); R14 (owner); R10 and R22 wait for the
  next document revision.

## Latched outputs (2026-11-27)

- **Owner fact, GOV-SD-19:** outputs are latched. The evaluator in
  `tools/build_machines.py` now models it, and the GOV-SA-06 feedback cell
  reads the latched region.
- **GOV-SA-23 (proposed):** an idle CES on each of the 18 machines.
  - The machines now carry 159 CESs: 97 of one event, 52 of two, 10 of three.
  - All 145 fixtures replay. `verify_machines.py` and the one-pattern gate pass.
- **Evidence.** For every fixture that asserts a decision, I appended three
  nominal steps:

  | Evaluator | Decision fixtures still holding it after three nominal steps |
  |---|---|
  | Latched, without GOV-SA-23 | 83 of 87 |
  | Latched, with GOV-SA-23 | only the intended GOV-SA-06 latches (GOV07, 09, 14, 16), and GOV08's permit, which is the stateless verdict under nominal latency |

- **Not done:** live confirmation that the engines write an all-zero output
  vector, which GOV-SA-20 also depends on. That is part of the governance live run.

## Simulated Sources (2026-11-27, GOV-SD-16)

- `governance-sources.json` now has `simulations`: 145 of them, one per fixture,
  across all 18 machines. They use 1,540 simulated Sources, one per input cell:
  1,437 constant, 99 square, 4 binary. Every one is deterministic in
  `globalStep`, under the SURFACE_SPEC sample formula.
- `tools/build_machines.py` fits each cell's values to a single waveform.
  - The options are constant; binary (1 for k steps, then 0); and square between
    two levels a and b (`dcOffset (a+b)/2`, `amplitude (a-b)/2`).
  - The build fails unless the composed vectors drive the machine exactly as
    its fixture does, under the latched evaluator (GOV-SD-19).
- The GOV-SA-06 feedback cell has no Source (`feedbackCell`): the engine feeds it.
- **Not done:**
  - a live run on the engines; governance is not yet in the extension corpus;
  - continuous fixture values sit 0.0001 inside a band edge (GOV-SA-01, for
    example 0.5251). If the engines quantize continuous cells (TD-R05), those
    values could leave the band live. The live run must confirm it (GOV-R32).

## Live run (2026-11-27)

Record: `acceptance/live-run-2026-11-27.json`. Probe: `tools/live_probe.py`.

- **Result:** 145 of 145 simulations agree 3-of-3 (C++, LSP, Scala) and match
  the latched expectation. Rust and Go agree on all 145. All 18 machines were
  registered at run time on the extension-corpus universe, with every declared
  region honoured. Plaintext lane.
- **Zero writes confirmed:** 7 simulations write an output and later clear it to
  all-zero, identically on five engines. GOV-SA-20 and GOV-SA-23 can rely on
  this.
- **GOV-R32 confirmed:** band-edge continuous values stay in band (19
  simulations).
- **GOV-R12, still open:** the 35 latch simulations ran with the feedback cell
  written by the probe, because the PE composition that would feed it exists on
  no engine. The machines' latch semantics agree; the composition itself is
  still to be built.

## Latches as automaton state (2026-11-27, GOV-SA-24, GOV-SD-22)

- **What changed:** the SR latches of GOV07, GOV09, GOV14 and GOV16 are each one
  closed CES. GOV14 and GOV16 have two set paths, so they carry two such CESs.
  - The CES is the set chain, then a hold cluster of one event per negated
    release literal, cross-linked through next-active lists, then the release.
  - `latch_q_prev` and the `latchFeedback` metadata are gone. GOV-SA-06's
    feedback cell is superseded, and GOV-R12 is closed.
- **Build:** 18 machines; 154 fixtures replay; 154 simulations. None has a
  feedback cell any more.
  - The simulated-Source fit gained non-integer frequencies (i/100, with every
    phase 0.05 clear of the threshold), so a two-level cell need not have equal
    runs.
- **Checks:**
  - No next-active reference leaves its CES.
  - GOV07 stays latched while the hold passes through each release literal in
    turn, and clears only when all of them are satisfied.
  - After the inputs return to nominal, only the four latch machines, and
    GOV08's stateless permit, still hold a decision.
- **Live run, 2026-11-27** (`acceptance/live-run-2026-11-27-sa24.json`): 154 of 154 simulations agree 3-of-3 and match the expectation, and Rust and Go agree on all 154. No simulation needed a feedback cell.

## Several initial events per CES (2026-11-27, GOV-SA-25, GOV-SD-23)

- **The rule (owner):** a CES may have several initial events and several final
  events, as R = (a+b)c and R = a(b+c) show.
- **GOV05:** the split pairs are one CES each.
  - `agent-requested` is R = (admit | epoch).
  - `pinned` is R = (admit | epoch) · pinned.
  - GOV-SA-04 is superseded, and GOV-R33 is closed.
- **Builder:** an `Alt` position emits one event per alternative, linked to every
  event of the next position.
- **Evaluator:** every initial event is always armed.
- **Verifier:** the shape check now requires initial and final events, closed
  next-active lists without duplicates, and reachability from an initial event.
  threat-dynamics' verifier takes the same rule.
- **Build:** 154 fixtures replay; both packages and the one-pattern gate pass.
- **Live, 2026-11-27:** all 8 GOV05 simulations agree 3-of-3 and match the expectation; Rust and Go agree on all 8.

## Phase 0 alignment (2026-12-13, GOV-SD-33, GOV-SD-34)

- **Intake indexed:** `intake/reality_engine_domain_lifecycle_ai_governance_regime.md` added to `admission-source-manifest.json` with SHA-256 `43feaa2c…` (`verify_package.py` passes). `SPECIFICATION.md` remains byte-preserved as a received file; generated release shapes and schemas use the unversioned `https://opencommons.org/ns/reality-engine#` namespace (GOV-SD-25).
- **Band relocated off `mutation-notification` (GOV-SD-33, TD-SD-09):** `mutation-notification` reserves `[17408:19455]`, colliding with the prior `[16960:17429]` and `[17440:17759]` bands. `ai-governance-regime` moved to `[19456:19925]` (`[19456:19727]` inputs, `[19728:19897]` outputs, `[19898:19921]` aggregator input, `[19922:19925]` verdicts) and peer `threat-dynamics` moved to `[19936:20255]`, clear of `mutation-notification` and `engine-clone-space` (`20480`).
- **5-of-5 quorum alignment (GOV-SD-34, RealityEngine_CI#839):**
  - `tools/governance_contracts.py`: `VOTERS` updated to all five voters (`RealityEngine_CPP`, `RealityEngine_LSP`, `RealityEngine_Scala`, `RealityEngine_Rust`, `RealityEngine_GO`), `FOLLOWERS` to `RealityEngine_Manager`; `PARITY-CERTIFICATE` uses `5-of-5-unanimous` with five voter entries; `AIBOM` requires five `votingEngines`; `AUDITOR-EVIDENCE-PACK` renames `parityCertificate3of3` to `parityCertificate` (recorded in `settled`).
  - `tools/build_machines.py` and `tools/build_asset_catalog.py`: `gate_3of3_parity` renamed to `gate_5of5_parity` across GOV04, GOV13, GOV15, `governance-sources.json`, and the catalog; authoring expectations updated to 5-of-5.
  - Regenerated all 18 machines, 16 agent behaviors, 21 schemas/templates, `releases/v0.0.3/` shapes and baseline verification, 33 contract fixtures (`kperf-parity-cert.four-voters.invalid.json` replacing `two-voters`), and `threat-dynamics`'s 11 machines and `threat-sources.json`.
- **Not done:** live 5-of-5 TLS-lane re-run and 5-of-5 CES shard re-recording on the relocated band (Phase 3); `pyshacl` release-shape run needs an interpreter with `pyshacl` (`RE_SHACL_PYTHON`).

## Phase 1 completion: Step 3 & Step 6 (2026-12-14)

- **Step 3 (`tools/build_requirements.py`, `tools/verify_requirements.py`):**
  - Generated `source-requirements.json` and `source-reference-map.json` following `ifrs-accounting` (GOV-SD-14, GOV-SD-16): 7 in-scope v1 frameworks (`ISO-IEC-42001:2023`, `ISO-IEC-42005:2025`, `EU-AI-ACT:2024-1689`, `NIST-AI-RMF:1.0`/`AI-600-1`, `OWASP-AGENTIC:2026`/`ACS v0.1.5`, `MITRE-ATLAS:2026`, `RE-BASELINE:V0.19-NIST`) and 6 explicitly declared out-of-scope v1 frameworks (`ISO-IEC-42006`, `CSA-AICM`, `CO-AI-ACT`, `TX-TRAIGA`, `CN-AISGF-3`, `MULTILATERAL-PRINCIPLES`).
  - Re-derived 24 v1 controls fixing the GOV-R28 / GOV-R22 crosswalk errors (separation of duties under ISO/IEC 42001 `A.3.2–A.3.3`, runtime oversight under `A.9.2–A.9.4`, automated event logging under `A.6.2.8`); updated `tools/build_asset_catalog.py` and `document-asset-catalog.json` to reference the pinned `source-requirements.json`.
  - Staged all 37 input signals (`7 M0-existing`, `25 M1-admission-v1`, `5 M2-hardening-post-admission`) and all 16 completion Sources (`M1-admission-v1`) with owning repositories and simulation fallbacks.
  - Verified: `tools/verify_requirements.py --self-test-mutations` passes (5 / 5 deliberate mutations caught: out-of-scope framework cited, signal dropped, A.3.2 misfiled under A.6, machine dropped from refmap, unknown evidence asset).
- **Step 6 (`tools/build_families.py`, `tools/verify_families.py`):**
  - Generated 7 accountable families (`families/aigov_w1_domain_admission.json` .. `aigov_w7_recertification.json`), 7 operational runbooks (`runbooks/*.md`), and `runbook-resolution.json` covering all 7 workflows, 18 machines, 16 agents and 21 asset types.
  - Enforces distinct `ownerName != reviewerName` (T15), W2 `PROVEN-RULE-SET` vs provisional `CANDIDATE-RULE-SET` (GOV-SD-32), and W6 reflexive anti-deadlock break-glass / key-revocation recovery.
  - Verified: `tools/verify_families.py --self-test-mutations` passes (5 / 5 deliberate mutations caught).
- **Remaining for admission:** Phase 2 cross-repo runtime prerequisites (`threat-dynamics` admission first, `localAssetStorageStack` frame writer, Manager A2A `AgentDriver` + T15 enforcement, M1 real Source producers, `s_safe`), Phase 3 Step 8 acceptance + TLS 5-of-5 + `DOMAIN_INTEGRATION_RUNNER`, Phase 4 Step 9 `approve-domain.sh`, and Phase 5 Step 10 deployment.

