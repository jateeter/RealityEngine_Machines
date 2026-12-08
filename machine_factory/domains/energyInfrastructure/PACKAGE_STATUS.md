# Package status and remaining decisions

**Status update — 7 December 2026:** [Current domain status and 12 open execution/dependency requirements](STATUS.md). All 39 AC01 conditions have dispositions; one is locally satisfied, 26 are ongoing constraints and 12 require work/evidence. Complete AC01 acceptance and domain admission remain outstanding.

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

## Latest actual execution — 2 December 2026

[Execution results](acceptance/EXECUTION_RESULTS.md): **3 candidate passes, 1 failure, 39 blocked**. Historical NOT_RUN and no-execution statements below describe the original planning baseline, not current execution history. Independent admission remains pending. AC33 revision authorization failed and is tracked in [#401](https://github.com/jateeter/RealityEngine_Machines/issues/401). Fresh native/protection supporting integration passed but adds no complete acceptance cases.


Current release milestone: **release-v0.0.4** for umbrella #264 and unfinished
EI04–EI24, per the [owner scope ruling](https://github.com/jateeter/RealityEngine_CI/pull/952#issuecomment-7353384086).
EI01–EI03 remain closed on the previous milestone. Domain/package/source version
numbers and dated historical V0.0.3 records are separate and remain unchanged.
See the [active completion plan](acceptance/COMPLETION_WORKPLAN.md).

## Current acceptance scope

The [owner-approved acceptance scope](acceptance/scope.json) governs this active document: **all required hardware is simulated**, and **template/generic assets may be used in every case**. EI04 must provide templates for each asset class defined by the associated applicable standards, with edition/clause traceability; EI18 must verify a simulated counterpart for every hardware dependency. Generic reference parameters replace site-specific prerequisites for corpus admission. Actual software execution and genuine admission/reviewer evidence remain mandatory. Physical equipment certification and field commissioning are separate future activities. Historical research notes retain their original research context and do not override this decision.

As of 24 November 2026: **DESIGN_PACKAGE_NOT_ADMITTED**, version 0.2.0.

Implemented package assets are the unchanged 187-definition clone, NIST PDF receipt, research-backed standards/public-implementation/RAG inventories, proposed lifecycle/security/agent/carbon contracts, documentary templates, 20 risk scenarios, 43 unexecuted acceptance cases and a ten-phase workplan. Actual offline integrity results are in [verification-summary.json](verification-summary.json). Its PASS applies only to package consistency and provenance.

Not performed: machine adaptation/new identity or allocation, source/service bootstrap, operational protocol/model/agent installation or integration, approved RAG extraction/indexing, production wire probes, native regression/reasoning, integrated software/simulated-hardware acceptance tests, accredited conformance, site commissioning, production risk acceptance, domain admission, deployment, domain-specific release or deployment. The baseline source package and GitHub issue backlog are published; EI03 reference-scope additions proceed through their own PR.

## Blocking design decisions and evidence

| Decision/evidence | Accountable role | Closure needed |
|---|---|---|
| Canonical identity and factory mapping | Domain/corpus owner | EI02 selects energy-infrastructure → energyInfrastructure with tested resolver support; no active domain admission |
| Coexistence and native plan | Domain/corpus owner | EI02 records 170 adaptations/17 replacements, ENI identities and nonactive [86016,102400) windows; EI08 must author behavior and recheck/register candidate ranges |
| Generic reference scope, utility roles, voltage and device cohort | Grid/protection owner | Reviewed generic scenarios and applicable standards/profile editions; actual site agreements/certificates optional for corpus acceptance |
| Reference settings, sensing/time budgets and critical-load plan | Grid/protection reviewer | Reviewed generic parameters with explicit units, provenance and simulation validity; no claim they are universal normative limits |
| Normative source and provider rights | Standards/RAG/data owners | Lawful acquisition, embedding/retrieval/redistribution scope and current source approvals |
| Native 2030.5 or required DNP/market profile | Adapter owner | Actual selected peer/library, license/maintenance review, immutable pins, exact supported option matrix |
| Security and operational authority | OT/operations owners | Named risk owners, approved zones/conduits, calibrated detection and residual-risk decisions |
| Model/agent/RAG qualification | localAI/OpenClaw/assurance owners | Actual artifacts, scoped tools/ACLs, prompt-injection/grounding/fallback benchmark and transport evidence |
| Carbon method, provider and target path | Carbon/grid owner | Reviewed generic accounting boundary, replayable provider fixtures, ledger and approved reference trajectory; real regional connection optional |
| Admission integration runner and test capacity | CI/simulation owner | Real isolated driver, exact candidate corpus reachability and simulated-required-hardware coverage and actual software execution evidence |

Implementation inventory selections mean **selected candidates for evaluation**, not production commitments or certification. DNP3 public-source licensing and OpenDNP3 archival status are explicit constraints; no unrestricted maintained DNP stack or native-wire-certified 2030.5 pair has been selected. CUPID's NATS/JSON extensions are not native IEEE 2030.5 conformance proof.

Source inspection anchors: CI `c985c0d7b592013d4d830b079d5af1663d407b6c`; localAI `edcb3f54b2f8810ec47b891a42f1b8a2916c42ca`; OpenClaw `f52fb9ba339c06f6f01cd941d94fde89b31d6359`; Manager `443520d5c54c99f546de8c4d01bd1682ef1b1840`; asset stack `cb2c4bbb771ddb30a7900c7745cb29e08bafb517`. These identify inspected source, not active runtime state. Future implementation must recheck current contracts and exact endpoints.

## Backlog publication

The current detailed backlog is [acceptance/issues.json](acceptance/issues.json). Publication status and actual GitHub URLs are recorded there. The original published issue snapshot records all 24 workstreams as PLANNED; current source progress is tracked separately and all 43 behavioral cases remain NOT_RUN. EI04 template/class coverage and EI18 simulated-hardware coverage are required future deliverables, not claims of complete template or simulator coverage. Partial source-backed assets and the offline storage component are described below.

## Published issue backlog

[Umbrella #264](https://github.com/jateeter/RealityEngine_Machines/issues/264) tracks the 24 workstreams [#265–#288](https://github.com/jateeter/RealityEngine_Machines/issues?q=is%3Aissue%20%22energyInfrastructure%22). [Issue index](acceptance/issues.json) records exact bodies, dependencies, primary case ownership and successful readback of all 25 published issues. [Coverage requirements](acceptance/coverage-requirements.json) enumerate obligations for all 47 standard entries and 43 cases; template/class and simulated-hardware fulfillment remain future work. No cases have run and the domain remains unadmitted.

## Source implementation progress

EI01 baseline is merged in [PR #289](https://github.com/jateeter/RealityEngine_Machines/pull/289), commit `eae885ea2f9ed8204bbe6c9c0a0de6fc2baa78c8`; its working branches were deleted. [Source-progress events](acceptance/progress.json) distinguish merged work from the original issue and phase planning snapshots.

EI03 now has [generic reference microgrids and authority](documents/workflow/reference-microgrids.md) and a [machine-readable scope](examples/reference-microgrids.json). These are scope specifications, not executed acceptance cases. EI02 now records [identity/coexistence](documents/workflow/identity-and-coexistence.md), [187 dispositions](machine-dispositions.json) and factory-path support. EI04 complete standards-defined class coverage remains pending; a partial public-model template library is now available below.

## EI02 identity implementation

[The identity decision](identity-decision.json) selects `energy-infrastructure`, preserves `energyInfrastructure`, and coexists with accepted energy. [Dispositions](machine-dispositions.json) cover all 187 originals with new ENI identities and a collision-checked nonactive native plan. [Identity guidance](documents/workflow/identity-and-coexistence.md) documents mapping, rewiring and compatibility. Candidate machines, registered domain ranges and behavioral acceptance remain unimplemented.


## EI04 partial source-backed templates

[The public-model library](assets/README.md) now supplies 112 reproducible SunSpec templates, exact source hashes, retained license and 46 explicit coverage gaps. Complete normative class coverage and simulator bindings remain pending; EI04 stays open. Existing complete-delivery planning flags do not describe this supplemental partial library.


### EI04 synthetic instance contracts

[Generic instance schemas, fixtures and validation](assets/README.md#generic-instance-validation) now cover all 19 functional role templates and seven document templates, plus selected raw SunSpec point bindings. Hosted tests reject invalid units/references and fabricated execution/approval claims. Draft instance validation does not establish complete normative classes, complete device profiles, safety review or simulation execution; EI04 remains open.


### EI04 reference topology instances

[Three reference topology fixtures](assets/README.md#reference-topology-instances) now reproduce the declared microgrid role, bus, connection and voltage assumptions. Validation rejects orphan/duplicate connections and scenario drift. These are topology contracts only; normative class coverage, engineering review, solver execution and behavioral acceptance remain pending.


### EI04 threat information taxonomy

[SC16 class/schema coverage](assets/threat-classes.md) now catalogs 43 STIX top-level object/container classes with clause locators and 14 supporting schemas, preserving a pinned BSD-3-Clause OASIS snapshot. Offline synthetic validation executes against these explicitly non-normative schemas. TAXII, nested/prose/errata review, normative completion and actual risk/control integration remain pending. No behavioral acceptance case or live threat assessment was executed.


### EI04 TAXII resource taxonomy

[SC16 TAXII resource coverage](assets/taxii-resources.md) now includes nine resources and two supporting records, an unchanged official source snapshot with Notices, generated project schemas and offline synthetic fixtures. This is resource-table coverage only; full prose/errata, secure peer behavior, normative completion and behavioral acceptance remain pending.


## Owner-selected FSGIM integration context

[ASHRAE Standard 201](assets/fsgim-integration.md), recorded as OP23, now governs the asset integration context. The current inventory has 47 standards/framework entries and 19 RAG source families. Crosswalks cover 19 reference roles, 112 SunSpec models and 58 OPC UA DI types. The original published backlog remains a historical snapshot; current context and source progress are explicit additions. Normative UML collection/equivalence, exact property/conformance mappings, reviewed operational instances and actual peer/simulator integration remain pending.


### Draft FSGIM asset/function bindings

[Four source-linked draft projections](assets/function-bindings.md) now cover the generic and three reference fixtures, with scoped identities, inactive functions, DI type facets and single-view resource accounting groups. This advances typed project bindings; normative model/property review, actual readings/units/time/boundaries, solver and protocol/runtime verification remain pending.


## EI05 synthetic measurement semantics

[Four source-bound active-power snapshots](assets/power-snapshots.md) now exercise exact decimal W/kW normalization, net-import-positive signs, selected FSGIM accounting boundaries, timestamp ordering, observation-time freshness and null-preserving quality exclusion. This is offline project-contract validation only. Native property/peer mappings, engineering review, energy/carbon balance, simulated required hardware behavior and corpus admission remain pending; all 43 behavioral cases remain NOT_RUN.


## EI05 offline SunSpec active-power subset

[The selected model 103/203 decoder and register replay](assets/sunspec-power.md) now connect pinned W/W_SF definitions to draft FSGIM accounting views, preserving signed values, missing-value sentinels and exact decimal scale conversion. This is offline byte-level software evidence only. Secure peer pairs, native status/time mappings, full simulated device behavior, engineering review and admission remain pending; all 43 behavioral cases remain NOT_RUN.


## EI05 offline meter energy intervals

[Selected SunSpec import/export counters and exact interval differences](assets/meter-energy.md) now provide separate synthetic Wh/kWh quantities linked to the draft facility PCC Meter. Missing data, resets/rollovers, scale changes and stale endpoints never become zero-energy assertions. This is an offline accounting prerequisite; no carbon factor, native peer, complete device simulation or admission is verified. All 43 behavioral cases remain NOT_RUN.


## EI14 synthetic imported-electricity carbon ledger

[The bounded retrospective ledger](assets/import-carbon-ledger.md) now computes exact energy-weighted imported-electricity emissions/intensity from compatible synthetic meter intervals and factors. Imports/exports remain separate; incompatible, missing or stale inputs cannot become zero intensity. Real providers, uncertainty, storage allocation, trajectories, safety/behavioral acceptance and corpus admission remain pending. All 43 behavioral cases remain NOT_RUN.


## EI14 draft synthetic storage carbon allocation

[The source-bound well-mixed storage pool](assets/storage-carbon.md) carries synthetic charging emissions through declared charge/discharge conversion losses into delivered energy and remaining inventory, with exact allocation conservation checks. This is a draft retrospective policy, not measured SOC, additional inventory emissions or operational approval. Idle losses, opening-state lineage, uncertainty, durable state, native simulation and acceptance remain pending; all 43 behavioral cases remain NOT_RUN.


## EI14 synthetic revision and trajectory archive

[The source-bound archive](assets/carbon-trajectories.md) preserves original/corrected synthetic reports and historical snapshot references while keeping forecasts and unadopted target examples separate. Digests check internal consistency, not signatures or real dispatch evidence. Durable history, trusted times, historical meter qualification, actual forecasts/targets, uncertainty, safety and acceptance remain pending; all 43 behavioral cases remain NOT_RUN.


## EI10 draft deterministic proposal rejection

[The REF01 generic storage screen](assets/proposal-screen.md) rejects selected energy reserve/capacity, power/step/import/export, critical-service, state-quality and revision violations independently of claimed carbon benefit. Passing permits only further simulation under an unapproved generic profile; control remains DENY and no execution path exists. Native authorization, solver/device behavior, concurrency, reviewed envelopes and all 43 behavioral cases remain pending.


## EI07 conservative synthetic risk posture

[The pinned STIX assessment and proposal bridge](assets/risk-assessment.md) now exercise evidence freshness, applicability/mapping and context revision checks with UNKNOWN/BLOCKED postures only. Unresolved evidence holds discretionary proposals without changing electrical/protection state or granting clearance. Actual feed provenance, risk acceptance, durable incident state, native control and all 43 behavioral acceptance cases remain pending.


## EI13 public implementation review packets

[The bounded review-only source lookup](assets/public-model-review.md) now prepares exact-source excerpts from selected pinned SunSpec/OPC UA DI material with locators, parent hashes, dependency context and retained license notices. Normative/live/private/operating requests abstain before source text reads. No source is admitted for model use, no index/model answer is created, and authenticated RAG/LLM integration and all 43 behavioral cases remain pending.

EI18 partial execution: [offline storage simulated hardware component](assets/storage-component.md) now supplies deterministic energy state, selected SunSpec power readback, process-local replay and injected fault holds. This does not run the 43 integrated acceptance cases or fulfill full hardware coverage.

EI09/EI18 component extension: version 0.2.0 adds separate cumulative import/export readback and source-bound REF01 interval evaluation; replay and rejected steps do not accumulate energy. See [component scope](assets/storage-component.md#cumulative-energy-readback-version-020). Full integrated acceptance remains pending.

EI11/EI18 partial restart evidence: [source-bound execution journal](assets/storage-component.md#source-bound-execution-journal-version-030) now reconstructs saved simulated histories by re-executing and checking receipts. This is offline reconstruction, without authenticated durable delivery, trusted history completeness or domain admission.

EI07/EI11/EI18 partial composition: [assessed risk execution holds](assets/storage-component.md#assessed-risk-execution-holds-version-040) connect source-bound conservative assessments to simulated proposal holds and journal reconstruction. No risk clearance, protection action, actual threat feed or integrated acceptance is claimed.

EI14 partial composition: [journal-derived import carbon accounting](assets/journal-carbon.md) now reconstructs source-bound applied intervals, excludes replay/held requests and computes exact retrospective energy-weighted synthetic intensity. This does not qualify providers, resolve opening storage carbon, establish facility-consumption intensity or run integrated acceptance.

EI14 partial storage evidence: [journal storage reconciliation](assets/journal-storage.md) independently checks energy and conversion losses, allocates new charging emissions as a subset of imports and preserves unknown opening/delivered/inventory carbon. Historical storage energy never replaces current UNKNOWN telemetry. Integrated acceptance and carbon qualification remain pending.

EI14 partial restatement evidence: [journal-backed reporting revisions](assets/journal-revisions.md) recompute import and new-charge allocation from the same journal, preserve historical snapshots and select reports without later correction values. Unknown opening carbon, provider qualification and integrated acceptance remain unresolved.

EI10/EI11 partial execution guard: [simulated snapshot preconditions](assets/state-preconditions.md) bind optional requests to run/state/source context, deny stale intents without state advance and survive journal reconstruction. This is not approval, a distributed reservation, a qualified gateway or full AC14 acceptance.

EI09/EI11 partial timing evidence: [logical observation-age evaluation](assets/observation-age.md) now expires stale observations during explicit evaluator-clock advances, without inventing plant energy or meter intervals. A matching snapshot cannot bypass age exclusion. This is not wall-clock monitoring, trusted synchronization, continuous plant dynamics or integrated acceptance.

EI12/EI17 partial model boundary: [strict model-proposal simulation review](assets/model-proposal-review.md) accepts only bounded state-bound JSON data, rejects instruction/tool/completion envelopes and evaluates on a discarded journal clone. No real model call, production tool registration, original-history mutation or operating authority is introduced.

### EI12/EI17 test-only real local-model round trip

[The bounded secure probe](assets/secure-local-model-probe.md) now sends only a
locally generated public synthetic fixture through the existing TLS 1.3/mTLS
Ollama front and reviews returned text unchanged on a discarded simulation clone.
A real nemotron-3-nano:4b-mlx completion produced SIMULATION_CANDIDATE_ONLY on
2026-11-29; original input stayed unchanged and control remained DENY. This is
provider-only test evidence, not identity attestation, RAG grounding, operating
authorization, qualified carbon optimization or integrated acceptance. The
existing reviewer remains offline. All 43 integrated cases remain NOT_RUN.

### V0.0.3 EI01–EI24 completion baseline

The [active completion workplan](acceptance/COMPLETION_WORKPLAN.md) and
[machine-readable checklist](acceptance/completion-workplan.json) cover all 24
issues without reducing the 47-standard or 43-case scope. EI01–EI03 were confirmed
closed on GitHub on 2026-11-29; EI04–EI24 remain open. The official FSGIM archive
still returns HTTP 403; the license hash was reverified. Diagnostics distinguish
checklist integrity from genuine tested-head admission.

[Durable local simulation storage](assets/durable-storage.md) now commits
source-bound journals/readback atomically and checks crash/restart, response-loss
replay and concurrent-writer behavior using actual SQLite and Node processes.
This is an EI11 component increment, not authenticated external execution or
integrated acceptance. All 43 cases remain NOT_RUN and control remains DENY.

### Owner-directed authoritative umbrella

[FSGIM is now the authoritative umbrella where applicable](assets/fsgim-authority.md).
The owner is attempting to obtain non-public standards; independent implementation
continues with available sources. Missing standards-specific coverage stays
explicit. BEDES/BuildingSync is the owner-selected DOE reference; ASHRAE 223
remains a researched alternative. Qualified adoption and IEEE/IEC mappings,
normative model collection and admission remain pending.

### Confirmed DOE building-data reference

The owner confirmed **BEDES / BuildingSync**. The authority policy and completion
workplan now select that reference for complementary building-energy terminology
and exchange-schema integration under FSGIM. ASHRAE 223 is not selected by this
decision. Version/license pinning, source receipts and validated crosswalks remain
pending; selection alone does not establish IEEE/IEC equivalence or admission.

### BEDES attribute and metric source audit

[The pinned BEDES mapping audit](assets/bedes-attribute-mappings.md) now inspects
659 terms, 5,558 list options, 7,336 attribute mapping rows and 8,000 enumeration
mapping rows for the BEDES 2.5 / BuildingSync 2.7.0 cohort. Nineteen selected terms,
source UUIDs/units, upstream paths and draft electrical/carbon compositions are
recorded. Lighting-only voltage and area/plant-flow emissions intensity cannot
be relabelled as PCC voltage or gCO2e/kWh. The unmodified BuildingSync schema and
license are retained; raw website XML/CSVs stay outside source, with hashes.
EI04 proceeds through these available mappings before seeking additional texts
for uncovered requirements. No source is indexed and all 43 cases remain NOT_RUN.

### Executable BEDES active-power binding

[The typed observation adapter](assets/bedes-power-observations.md) now connects
BEDES Power/W identifiers to existing FSGIM/DI accounting views and exact power
normalization. Its SunSpec composition decodes selected model 103/203 byte
vectors and records actual block/model digests. Wrong units, asset/boundary/time
bindings and profile drift reject; stale or unknown values stay null. No new
native Source, peer, runtime DI node or operating authority is introduced. This
advances EI04/EI09 preparation; all 43 integrated cases remain NOT_RUN.

## BEDES electricity interval binding

The [electricity interval adapter](assets/bedes-energy-interval.md) binds actual
offline SunSpec 203 counter differences to audited BEDES Electricity / Resource
Value / Wh identifiers, preserving the selected PCC Meter, FSGIM function and
OPC UA DI facet. Import and export remain separate exact decimal values.
Unusable intervals retain nulls and reasons; no emissions factor, carbon
intensity, authenticated peer, native Source write or operating authority is
implied. This advances EI04/EI09 preparation; all 43 integrated cases remain
NOT_RUN and domain admission remains unperformed.

## BEDES emissions-factor composition

The [carbon adapter](assets/bedes-carbon-binding.md) composes BEDES electricity
intervals and explicitly scoped synthetic CO2e factors. It converts g to kg
exactly for the BEDES kg/unit composite and preserves the existing ledger's
exact energy-weighted imported-electricity ratio in gCO2e/kWh. Missing or
unusable rows hold all aggregates; zero imported energy leaves intensity
undefined. Provider qualification, native Source writes, operating authority
and normative equivalence remain unasserted. This advances EI04/EI09/EI14
preparation; all 43 integrated cases remain NOT_RUN.

## BEDES current, voltage and frequency observations

The [electrical point adapter](assets/bedes-electrical-binding.md) decodes
selected SunSpec 203 current, line-neutral voltage, line-line voltage and
frequency into typed BEDES composites. It preserves native point definitions,
voltage references, selected PCC Meter/FSGIM context and abstract DI facets.
Missing/stale/bad data stays null with reasons, without zero fallback or
protection approval. This is offline serialized synthetic readback only;
EI04/EI09 remain open and all 43 integrated cases remain NOT_RUN.

## Authenticated software-peer readback

The [isolated SunSpec TLS peer](assets/authenticated-sunspec-peer.md) now performs
real read-only MBAP/TLS exchange and passes received bytes to the BEDES
electrical adapter. The local probe verified TLS 1.3/mTLS, bilateral pins,
revocation and downgrade/plaintext/write refusal using disposable install-tool
CA material. This is a selected TEST_ONLY software subset, not full protocol
conformance, authenticated asset truth or native Source integration. All 43
integrated cases remain NOT_RUN and control remains DENY.

## Durable observation acquisition and consumption

The [observation inbox](assets/durable-observation-inbox.md) binds actual
authenticated polls to a persistent inbox identity, selected peer certificate,
PCC Meter/source context and source/configuration fingerprint. Locally sequenced
receipts are consumed once in order across reopen; failed validation rolls back.
The live test performed two mTLS polls and refused out-of-order/replayed
consumption. Collector time remains locally unqualified and sensor quality
UNKNOWN, so no healthy predicates or native Source writes result. This does not
prove device anti-replay, physical truth or domain acceptance. All 43 integrated
cases remain NOT_RUN.

## Signed simulator observation evidence

The [signed simulator evidence path](assets/signed-simulator-observations.md)
verifies detached statements under the configured peer-certificate key. Epoch,
sequence, source time/uncertainty, quality, calibration label, block digest and
configuration digest are checked before atomic receipt consumption. Valid GOOD
statements enable simulation-scoped numeric BEDES data; BAD/UNKNOWN stays held.
The actual mTLS test refused tampered and replayed evidence after reopen. This
is out-of-band project evidence, not a Modbus metadata extension or physical
truth qualification. Native Sources and operating authority remain disabled;
all 43 integrated cases remain NOT_RUN.

## Independent steady-state observation screen

The [independent scenario oracle](assets/independent-observation-oracle.md) now
screens signed simulator observations against separately pinned exact-decimal
fixture ranges. A live mTLS readback of a correctly signed 1,000 V line-neutral
value was held with its raw value and GOOD signer assertion retained; its
usable value became null. Range decisions are separate from signature validity
and are retained with signed evidence. These are narrow test expectations, not
protection limits or complete physical truth checks. Native Sources remain
disabled and all 43 integrated cases remain NOT_RUN.

## Inactive candidate native Source bindings

The [Source draft producer](assets/observation-source-bindings.md) now maps
verified/screened observation states to the first planned extension block's
32-cell input region. It emits 17 inactive simulated Source bodies for point,
aggregate and signature predicates; reserved cells remain zero/unwritten. The
actual mTLS positive/false-data probe round-tripped 34 inactive bodies through
Manager's Source-create normalizer. No runtime registration, activation, vector
write or active reservation is claimed. All 43 integrated cases remain NOT_RUN.

## First authored factory candidate machine

[ENI_EXT_ObservationQualification](assets/observation-candidate-machine.md) is
now authored in candidate-machines with 97 exact, disjoint single-event CESs.
Canonical schema/one-CES-one-pattern validation and an independent exhaustive
17-cell binary oracle pass. The live mTLS/signature/Source-normalizer chain maps
to its expected offline eligible/HOLD outputs. Identity and Source bindings now
truthfully report one authored factory candidate; the 187 original clones and
legacy adaptation dispositions remain unchanged. No native engine execution,
active allocation, deployment, cloning or operating authority is asserted.
All 43 integrated cases remain NOT_RUN.

## Native C++ core candidate rehearsal

The [fresh C++ rehearsal](assets/cpp-native-candidate-rehearsal.md) loaded the
exact candidate and passed all 97 fixtures at the planned input/output offsets.
Repeated eligible frames and explicit HOLD/UNKNOWN/recovery transitions passed.
It confirmed a blocker: unmatched all-zero input emits no new result and retains
a prior ELIGIBLE output when that value is carried in the seed. No native PE
Source or server was started. Activation stays blocked pending independently
enforced expiry/invalidation, PE ingress and cross-runtime verification.
All 43 integrated cases remain NOT_RUN.

## V0.0.3 transactive addition

The [consolidated release plan](TRANSACTIVE_RELEASE.md) adopts the OASIS EI/CTS and NIST TN 2384/2387 findings. Local participant projection checks are implemented; complete wire semantics, actual PE expiry and integrated acceptance remain pending. The owner deferred running the NIST reference stack to a possible later Intel Mac; reference reproduction does not gate V0.0.3. No operating authority or admission is granted.

## Native PE source-loss refinement

The [fresh native rehearsal](assets/cpp-native-candidate-rehearsal.md) now registers
a TEST_ONLY sensor through the real PE core and composes it with the candidate.
All 97 original fixtures pass. Expiry zeroes input but retains eligible output;
deactivation/removal can preserve old input through feedback and emit a new
eligible result. Current-source validity must be checked independently at use
time; new classification output alone is insufficient. No service Source or
accepted-domain activation, command authorization or integrated acceptance is
claimed. The deferred NIST reference stack is not required for this work.

## Native observation-validity gate

A [process-local simulation validity gate](assets/observation-validity-gate.md)
now checks the actual native PE source, monotonic lease, writer epoch and revision
at consumption. It re-evaluates current input and rechecks validity before the
local simulation callback. Native tests cover 25 gate scenarios plus the original
97 fixtures. The component assumes authenticated ingress and a synchronized core
owner; secure service integration, operating authority and full EI09/EI10 closure
remain pending. Denials invoke no simulation callback. All 43 cases remain NOT_RUN.

## Authenticated native ingress bridge

The [TEST_ONLY authenticated bridge](assets/authenticated-native-ingress.md)
connects the existing mTLS/signed durable inbox to the actual native RE/PE gate
in the same process. Grants bind inbox/configuration, certificate, epoch and
source pins; caller frames/authentication flags are not accepted. The owner and
native core serialize access and check local grant validity at use. This is not
a deployed PE API or an operating grant; durable grant revocation, production
enrollment, command authorization and all 43 integrated cases remain pending.

## Durable writer authority

[Explicit durable writer enrollment](assets/writer-authority.md) now gates local
grant issuance and native use. Enrollment/authority IDs are pinned; committed
epoch and certificate-pin revocations survive reopen, and revoked epochs cannot
be reactivated. The native lease is rechecked after authority I/O. This advances
the earlier process-local bridge; protected production administration, rollback
defenses, operating authorization and all 43 integrated cases remain pending.

## Pinned bootstrap and scoped local authorization

The [local bootstrap](assets/authority-bootstrap.md) now pins authority identity
and OS owner through a separately supplied file hash. The native probe uses an
admin handle for enrollment and a scope-bound ingress handle for delivery. Missing
or changed bootstrap state fails closed; ingress cannot enroll or revoke another
writer. This is not remote administrator authentication, arbitrary-code isolation
or privileged rollback protection. Operating commands and all 43 cases remain
disabled/unrun pending the remaining service and admission work.

## Projection transport refinement

The [selected Node projection boundary](assets/projection-tls.md) now requires
certificate-pinned mTLS and bounded framing, with no stdin/plaintext fallback.
Peer, downgrade, revocation, bounds and worker-loss probes plus the native bridge
run qualify this isolated link only. Remaining process/deployment boundaries and
all 43 integrated cases require separate acceptance evidence.

Projection recovery refinement: `tools/run_projection_recovery_probe.py` now
rehearses abrupt worker loss, unchanged durable watermarks, exact pending receipt
recovery under the same identity, replay refusal, explicit certificate rotation,
stale-scope/rebinding refusal, fresh acquisition and revoked-worker restart
refusal. This is isolated TEST_ONLY software evidence; it does not run AC43 or
qualify collector/host crash recovery. All 43 integrated cases remain NOT_RUN.

Collector crash refinement: `tools/run_collector_crash_probe.py` verifies four
SIGKILL scenarios around poll/consume commit boundaries using disposable actual
mTLS software peers. Recovery checks atomic receipt/watermark state, SQLite
integrity and replay refusal. This is unsigned held-observation process-crash
evidence, not in-commit power-loss, native delivery or integrated AC43 evidence.
All 43 integrated cases remain NOT_RUN.

Signed collector crash refinement: the crash probe now covers seven scenarios,
including proof insertion before watermark update and signed pre/post-commit
SIGKILL. Signed proof/watermark atomicity, exact evidence/certificate persistence,
stale/tampered evidence refusal and replay refusal are verified in isolation.
No native delivery, backup rollback or integrated AC43 qualification is claimed;
all 43 integrated cases remain NOT_RUN.

Backup recovery refinement: `tools/backup_recovery.py` supports explicit pinned
quiescent archive export and quarantine-only recovery into fresh empty inbox,
authority, bootstrap, epoch and certificate scope. No archived grants/receipts
become active; owner reenrollment and fresh signed acquisition are required.
`tools/run_backup_recovery_probe.py` verifies this path using disposable mTLS
software peers. Whole-installation rollback or bypass by a privileged owner is
not prevented; native delivery/deployment and integrated AC43 remain unqualified.
All 43 integrated cases remain NOT_RUN.

Native delivery recovery refinement: inboxes now journal native delivery intents
and acknowledgements. Authenticated ingress fences unresolved intent on restart,
revokes the old enrollment, and requires explicit fresh-scope requalification.
The native crash probe checks four SIGKILL boundaries and fresh simulation after
requalification; this is isolated candidate evidence, not exactly-once delivery,
deployed native quorum or integrated AC43. All 43 integrated cases remain NOT_RUN.

Required-member fanout refinement: the local C++ candidate wrapper requires
exact member coverage and matching bounded native results, revokes all members
on partial failure and preserves uncertain delivery for explicit requalification.
The actual probe uses three distinct C++ contexts and verifies healthy agreement,
a real closed-member failure and fresh-scope recovery. This is not C++/LSP/Scala
voting quorum or conformance-follower qualification; deployed quorum/fanout and
integrated AC43 remain open. All 43 integrated cases remain NOT_RUN.

Three-voter core refinement: the isolated source-built C++/Lisp/Scala classifier
comparison covers all 97 authored cases plus five seeded-output cases. All 102
matched expected outputs and each other in the bounded 16-cell projection.
Shared zero-input retention of prior ELIGIBLE output remains an execution-safety
blocker without the explicit validity gate. This is core parity, not deployed
quorum or follower qualification; all 43 integrated cases remain NOT_RUN.

Native gate port refinement: factory-local Lisp and Scala gates now enforce
source identity/value/stamp, activity/TTL, assembled-frame integrity, current
classification, monotonic validity lease and owner-at-use checks against real
RE/PE cores. The explicit three-voter validity profile covers 26 named decision
scenarios. This is not an authenticated transport bridge: acquisition signature,
durable authority/delivery recovery and deployed quorum/follower integration
remain open. All 43 integrated acceptance cases remain NOT_RUN.

Authenticated worker refinement: verified acquisition and durable writer authority
now reach native Lisp/Scala gates over scoped pinned mTLS, alongside in-process
C++. Workers request real owner-at-use verdicts; no cached authentication flag
or plaintext/stdio frame path is supplied. The explicit native probe checks
three-runtime GOOD/HOLD/GOOD, expiry/recovery/revocation and 22 refusal paths.
This is local TEST_ONLY fanout, not deployed quorum/follower, remote-admin or
integrated AC43 qualification. All 43 integrated cases remain NOT_RUN.

## AC01 dispatch/readback rehearsal

The [bounded dispatch rehearsal](assets/ac01-dispatch-rehearsal.md) executes three
held-interval storage steps and three denied requests, comparing actual component
receipts and subsequent observations with an independent Python Decimal oracle.
This establishes a reproducible simulator/readback prerequisite, not authenticated
command execution, dynamic protection or integrated AC01. All 43 cases remain NOT_RUN.

## Scoped simulation command prerequisite

The [one-use command gateway](assets/scoped-simulation-command.md) connects trusted
native simulation qualification to a fixed disposable storage adapter, binding
asset, setpoint, opening state and source hashes. It consumes capabilities before
use and prevents STEP adapter entry on denial. Its live C++ probe exercises signed
mTLS acquisition and durable owner revocation. This is a local test-only bridge;
atomic in-adapter fencing, persistent intents/reconciliation, deployed command
identity and integrated protection remain pending. All 43 cases remain NOT_RUN.

## Durable simulation command intent

The [scoped simulation gateway](assets/scoped-simulation-command.md) now supports
a private durable command slot: commit PENDING before native evaluation/adapter
entry, ACKNOWLEDGED only after checked readback, and no slot reuse after reopen.
Abrupt-exit and reconstructed-gateway tests preserve uncertainty without retry.
This does not reconcile independent plant state, prevent owner rollback or fence
authority atomically inside the adapter. All 43 cases remain NOT_RUN.

## Fenced durable plant and reconciliation

The [scoped command probe](assets/scoped-simulation-command.md) now binds intent
to a persistent simulated plant, checks native/owner authority under the plant
writer transaction before evaluation and before commit, and rolls candidate state
back on refusal. Read-only reconciliation reconstructs journal events without
retry, acknowledgement or permission restoration. Cross-database revocation/commit
atomicity and privileged rollback defense remain open. All 43 cases stay NOT_RUN.

## Serialized authority and plant commit

The [scoped simulation command](assets/scoped-simulation-command.md) now holds the
exact authority writer reservation through durable simulated plant commit. Native
checks reuse that transaction on the owner thread; competing revocation is an
explicit noncommitted contention error, and prior committed revocation denies
entry. This closes the local policy-revocation/check-to-commit race by ordering.
It is not a distributed or two-database atomic state update. Crash reconciliation
keeps intent consumed; power-loss and privileged rollback remain unqualified.
All 43 integrated acceptance cases remain NOT_RUN.

## Owner accepted command transaction scope

The [architecture decision and remote-peer requirements](assets/command-transaction-decision.md)
retain the local serialized command path and durable intent/reconciliation for
V0.0.3. RF01–RF08 define receiver fencing, lease, deduplication, readback and
recovery requirements before simulated remote execution. Distributed transaction
infrastructure is outside the current scope absent a new approved multi-store
invariant. All 43 integrated cases and EI01–EI24 closure obligations remain required.

## Independent discrete protection model

The [separate simulated relay](assets/independent-protection.md) now evaluates
explicit generic voltage/frequency, stored energy and power limits without using
the proposal screen. Its protected durable adapter checks before evaluation and
commit, blocks unsafe steps and rolls candidate state back on a late fault.
Trip output is process-latched; no breaker action or continuous monitor exists.
Limits remain unreviewed; authenticated sensor integration, persistent trip state
and engineered fallback/lifecycle behavior remain pending. All 43 cases stay NOT_RUN.

## Durable trip latch and simulated breaker interlock

The [durable protection relay](assets/independent-protection.md) now persists OPEN
trip state and reserves the protection interlock across protected plant commits.
Trips commit before outward results and abort candidate plant state; ordinary
restart and nominal readings cannot reclose the simulated interlock. No reset API,
breaker electrical model, physical operation or anti-rollback claim is supplied.
All 43 integrated acceptance cases remain NOT_RUN.

## Signed protection source binding

The [persistent protection sample verifier](assets/signed-protection-source.md)
now checks pinned signatures, exact plant/epoch/profile scope, schema/freshness
and durable replay state before releasing simulator samples to protection. Tests
compose it with the durable plant and interlock for healthy execution, tampering
denial and a signed late-fault rollback. No physical-truth, remote-channel or
integrated acceptance qualification is claimed. All 43 cases stay NOT_RUN.

## Native command and secure protection peer rehearsal

The [combined native/protection peer probe](assets/native-protection-peer.md) joins
the current C++ command gate with signed protection samples fetched over actual
pinned mTLS. It tests healthy execution, signed late fault, tampered evidence and
replay at the durable plant boundary, plus explicit negative TLS handshakes.
This remains an isolated single-core software rehearsal, not deployed identity,
physical truth, electrical breaker behavior or an integrated acceptance result.
All 43 cases remain NOT_RUN.

## Owner supplied BACnet stack candidate

The [pinned BACnet/SC candidate assessment](assets/bacnet-stack-candidate.md)
records the supplied public repository, FSGIM/DI/BEDES integration boundaries,
secure-profile and implementation gaps, and an EI04/EI05/EI09/EI15/EI18 roadmap.
No dependency is adopted, built, installed or certified by this inspection.
All 43 integrated cases remain NOT_RUN.


## EI05 frozen read-only meter peer subset

[Profile and interface dispositions](assets/ei05-peer-selection.md) now distinguish the implemented SunSpec 203 mTLS peer from offline decoders and unselected native protocols. The source-pinned option runner checks literal wire responses and unsupported services; independent review, dependency SBOM, other protocol peers and full AC06 remain pending. No new complete acceptance pass is asserted.


## EI05 measured runtime composition

[Runtime provenance](acceptance/ei05-runtime-provenance.json) records fresh successful meter/projection probes, supplier Python/OpenSSL SPDX receipts, seven hashed native files and distinct Python/Node TLS versions. Complete dependency qualification remains blocked by missing Node supplier composition/installation evidence and pending bundled/OS, vulnerability and independent license review. No runtime was installed or replaced.


## EI05 Node archive content match

[Node distribution evidence](acceptance/ei05-node-distribution.json) verifies the existing cached archive against the official HTTPS checksum and installed executable/license equality; 43 bundled license sections have hashed pointers. This narrows missing archive provenance but does not establish release-signature verification, a complete supplier SBOM, vulnerability clearance or independent approval. No installation changed.


## EI05 bounded advisory findings

[The dated gate](acceptance/ei05-advisory-result.json) reports BLOCKED_OPEN_ADVISORIES: five measured OpenSSL component/advisory version matches and the pending Node December 9 disclosure. This supersedes NOT_PERFORMED only for the explicitly reviewed primary-source subset. Independent exposure disposition, broader database review and remediation qualification remain open; no runtime installation changed.


## EI06 discrete operating lifecycle

[Generic lifecycle and envelope](assets/microgrid-lifecycle.md) now implement evidence-gated planned/unplanned island transitions, synchronization dwell, permission/readback checks, close-intent expiry, unsupported black start and latched trip refusal. Twelve focused software tests pass. This is not the complete independent relay/electrical solver join or AC01–AC05 acceptance; synthetic service/protection assertions and all parameter/reviewer limitations remain explicit.


## Latest integrated request-bound rerun

[Fresh execution results](acceptance/request-bound-execution-results.json) at source 34087397 report **4 candidate passes, 0 failures, 39 blocked**, including corrected AC33 requested-vintage rejection. [Binding contract](assets/factor-request-binding.md) distinguishes the strict integrated path from legacy unqualified offline arithmetic. Initial failure evidence remains retained. No independent case/domain admission or signed request/rights approval is asserted.


## Latest boundary-accounting integration

[AC28 flow model and execution](assets/boundary-flows.md) advance the current integrated result to **5 candidate passes, 0 failures and 38 blocked** at source 67e643eb. Production/consumption intensities and flow emissions remain separate with exact conservation in the declared no-storage/no-loss model. Prior runs and the initial AC33 failure remain retained. Independent admission is pending.


## Current diagnostic and three-voter evidence

`tools/report_completion.py` now derives the latest 5 pending-review passes and 38 blocked cases from a hash-indexed execution history, preserving the original 43-case admission baseline and historical AC33 failure separately. [Native voter evidence](acceptance/native-voter-execution.json) adds 102 classifier and 26 validity cases with three-of-three oracle agreement, plus 22 actual mTLS worker negative refusals. These supporting checks add zero complete acceptance passes and do not establish deployed quorum/follower or admission qualification.
