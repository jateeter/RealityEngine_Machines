# Energy-infrastructure completion review and roadmap

Reviewed 26 December 2026. Machines baseline: `f001ff0b9a3f327574787b8dc38220fb25f3dd46`; CI baseline: `98cf10dbc89bb01c07402624c20d1da96e1a081c`. This is an additive planning review of repository evidence and current GitHub states, not a new behavioral execution, acceptance decision or certification. [Source snapshot](completion-review-2026-12.json).

## Status and release boundary

**The nominal acceptance-workflow proof is complete; general domain acceptance, independent certification and real corpus admission are not.** EI01–EI03 are closed. EI04–EI24 (21 workstreams) and umbrella [#264](https://github.com/jateeter/RealityEngine_Machines/issues/264) remain open in V0.0.4. Issue counts are bookkeeping, not a percentage of engineering completed.

The [18 December current-status overlay](CURRENT_STATUS.md) preserves the authoritative 43-case coverage classification: one separately accepted AC01 nominal workflow-proof scope adds zero general acceptance passes. The other 42 cases are not accepted by that receipt; historical component/subset execution does exist. No claim that none of them ever ran is warranted.

[CI #1087](https://github.com/jateeter/RealityEngine_CI/issues/1087) remains CLOSED. The later [owner amendment](https://github.com/jateeter/RealityEngine_CI/blob/98cf10dbc89bb01c07402624c20d1da96e1a081c/releases/release-v0.0.3-energy-infrastructure.md) includes PR #1156's synthetic receiver/Source fixture qualification in V0.0.3. This is a documented scope amendment, not full domain acceptance or reopening of all deferred work. Original hash-bound packets retain their earlier V0.0.4 labels. Remaining completion work stays V0.0.4. This review does not assert that the entire suite release has shipped.

## What is established and what is still missing

| Area | Established evidence | Completion gap |
| --- | --- | --- |
| Factory/corpus | Published baseline, identity decisions, 187 inherited definitions and an extension candidate; accepted nominal workflow proof and TEST_ONLY admission rehearsal | Complete the actual adapted candidate, composition/Source allocations and real tested-head admission |
| Assets | Sixteen declared nominal BACnet asset kinds, templates and bounded 49-point/native component evidence | Close each applicable class/function/mode requirement with a reviewed simulation and oracle; nominal kinds are not full standards-class coverage |
| BACnet | Secure-channel components, Source/control/readback, bounded recovery and per-asset/gateway work | Current-source managed cold-start, PE-to-RE machine effects and actual five-voter integration across supported modes |
| MQTT/ChirpStack | Published pinned images, real broker TLS tests, synthetic ChirpStack events, secured runtime/audit work and broker process-crash evidence | Native Source TTL/lease and restart integration, supervisor/subscription lifecycle, BACnet wrapper and selected ChirpStack/LoRaWAN integration scope |
| Receiver restart | [PR #1156](https://github.com/jateeter/RealityEngine_CI/pull/1156) is MERGED; all final hosted checks succeeded, including receiver qualification, Scripts Unit Tests, shared-core parity and Test Summary | Its Source service is synthetic, not a native PE. Component parity is not domain-specific all-voter Source/behavior proof |
| Security/supply chain | Identity/protocol refusal tests, historical package remediation and retained evidence | Compiled Mosquitto binary provenance/advisories, exact deployment trust, remaining vulnerability dispositions and declared-fleet retirement |
| Specialists | A2A/OpenClaw adapters, OWL-S representation and bounded live advisory evidence | Role-bound live operating reliability, independent authorization, correlated completion/readback and independent capability certification |
| Standards/RAG | Substantial public-model mappings and inventories | Reviewed applicable coverage, operational rights-approved retrieval, injection/leakage/lifecycle evaluation and grounded outputs |
| Carbon | Synthetic accounting, revision/storage examples and a reported AC33 repair present in current main | Qualified factor rights/identity/revisions, approved accounting policy and reviewed metric execution; accepted AC01 still leaves intensity uncomputed |
| Admission | Preparation/proof/rehearsal machinery and owner dispositions | Actual independent review/certification, authentic exact-source acceptance and real finalization/deployment receipts |

The latest BACnet workplan still contains some old three-voter/follower terminology. The completion candidate must use the current five voters: C++, LSP, Scala, Rust and Go; Manager's TypeScript PE is nonvoting. Preserve old receipts and update current guidance instead of rewriting history.

## Definition of completion

Freeze a finite, reviewed simulated operating scope and its applicable profiles. Every required hardware asset is **Simulated Required HW**; generic/templates are allowed in every case. Physical procurement, OEM/site records, physical certification and a running UCEF/HLA reference stack do not gate this corpus target.

Completion requires all applicable asset/function obligations and acceptance cases to have genuine exact-source execution evidence, independent expected results and accountable dispositions; an accepted software candidate must then pass independent review/capability certification, official native regression, real corpus admission, immutable packaging and simulated commissioning/recovery. A reviewed applicability decision can narrow a claim; an unsupported implementation cannot silently waive a required case. Production admission here means authentic software/corpus admission, not a claim of field-equipment certification.

## Dependency-ordered workplan

| Gate | Work and owning backlog | Objective exit evidence |
| --- | --- | --- |
| G0 — reconcile the acceptance ledger | Machines #264, EI04–EI24; CI #1066/#1092 | For every EI workstream and AC01–AC43, join existing implementation, exact executed revision, independent oracle, original failure, reviewer decision and residual work. Distinguish implemented-but-unreviewed from missing implementation. Preserve the frozen baseline and publish additive dispositions |
| G1 — freeze the candidate and applicable coverage | EI04/05/06/08/18; #268–#272/#282; W01/W02/W06 | Review BACnet-as-FSGIM-surrogate class/function/mode matrix, OPC UA DI and BEDES/BuildingSync attributes, units/signs/time/quality and safety bounds. Assign each of 187 inherited definitions a candidate/exclusion/provenance disposition. Every required asset has a versioned simulated model/template and independent oracle |
| G2 — complete the real native observation/recovery path | EI09/11/19; #273/#275/#283; CI #1066/#1092 | Managed cold-start from pinned builds; authenticated BACnet/MQTT observations become actual native Sources, PE-to-RE perceptions and candidate machine effects. Verify runtime identity, allocation, TTL/quality/clock boundaries, disconnect, restart, missing/replaced Source refusal and safe retirement on all five voters. Do not treat a synthetic API service as native qualification |
| G3 — close the governed operating loop | EI07/10/12; #271/#274/#276; specialists #492; W05/W07–W11 | Named roles and trusted endpoints: observation → proposal → independent deterministic authorization/feasibility → dispatch → one simulated effect → independent BACnet readback/completion. Demonstrate timeout/lost-reply/state-change/revocation behavior with no automatic replay or authority restoration. Specialists may be agentic; signing authority remains outside the LLM |
| G4 — qualify carbon, semantics and RAG | EI13/14; #277/#278/#401; W06/W08 | Approved carbon boundary/method and qualified provider/rights/region/time/vintage binding; independent weighted-energy accounting, storage/export/zero-denominator/unknown/revision cases. Rights-approved pinned RAG corpus, scope controls and measured grounding/leakage/injection/lifecycle results. Review the existing AC33 repair rather than reimplementing it |
| G5 — finish security and adverse recovery | EI07/11/15/17; #271/#275/#279/#281/#406; W09 | Exact-source/image/model SBOM and advisory dispositions, compiled-binary assessment, live identity/rotation/revocation and isolation evidence. Close supported fault combinations: partial starts, broker/Source/receiver failure, storage outages/loss/corruption, incident containment and accountable recovery. Inventory the declared actual fleet; undiscovered hosts remain unverified |
| G6 — execute and disposition all acceptance groups | EI16/17/20; #280/#281/#284 | Reconcile existing subset runs, then run every applicable AC01–AC43 case against the frozen complete candidate. Record failures, blocked cases and reviewer-approved applicability explicitly. Component counts and the nominal AC01 proof cannot substitute for general case acceptance |
| G7 — stage and regress the exact candidate | EI19/21; #283/#285; W11/W12 | Official preparation, corpus/schema/composition/identity checks, sibling contracts and domain-specific current-source five-voter regression pass on the exact candidate. Include actual transport/provider/model/specialist joins. Broad hosted shared-core parity alone is insufficient |
| G8 — independent certification and real admission | EI22; #286/#492/#482 | Apply the actual trust/competence/conflict policy; obtain exact-scope independent organizational capability review/certificates and current revocation/status evidence. Author/owner proof and a different GitHub account alone do not establish independence. Authenticate tested-head acceptance, publish CI evidence and Machines ledger, then perform real finalization; TEST_ONLY cannot stand in for it |
| G9 — package, commission and hand over | EI23/24; #287/#288 | Immutable accepted source/image manifest, pull/install/start/readiness/stop and simulated restore/requalification evidence on a clean owned environment. External secrets and operator runbooks included. Preserve previous digests/tags, failure records and rollback artifacts; no overwrite of published versions |

G1, G4 and the review/security preparation in G5 can proceed in parallel. G2 enables G3's native proof; G1–G5 feed G6. G6 → G7 → G8 → G9 is the release/admission critical path. Reviewer/trust readiness should start immediately rather than waiting until G8.

## Acceptance batches and carbon objective

Use the existing 43 cases, grouped to keep integrated work reviewable:

1. **Operating microgrid and observation path:** AC01–AC08, including islanding/restoration/black-start applicability and sensing/time quality.
2. **Safety, trust and ambiguous execution:** AC09–AC25, including false authenticated observations, replay, timing, privileged writers, stale approval, protection, forged completion, prompt injection and resource/supply-chain failures.
3. **Electricity carbon intensity:** AC26–AC35, separating intensity from absolute emissions, method/boundary, energy weighting, storage/export, factor failure/rights/vintage/revision and unsafe proposals.
4. **RAG, release and recovery:** AC36–AC43, including rights/grounding, model/tool failure, provenance, secure commissioning, native parity, authentic admission and incident recovery.

For an approved import-based metric, the independently checked computation is `sum(import_kWh × qualified_factor_gCO2e_per_kWh) / sum(import_kWh)`. A zero denominator is undefined; unknown/unqualified factors must not become zero emissions. Facility-consumption intensity, location/market methods, storage opening lineage/losses, export/avoided-emissions treatment and temporal/geographic alignment need explicit separate policy. Synthetic demonstrations do not establish measured carbon reduction.

AC33's revision-binding repair at `34087397` is an ancestor of reviewed main; current evaluator code enforces the requested provider/revision. [Issue #401's follow-up](https://github.com/jateeter/RealityEngine_Machines/issues/401#issuecomment-7369985056) still limits it to TEST_ONLY and keeps independent review open. Close the remaining authorization/rights/review requirements and rerun on the frozen release candidate before promoting its disposition.

## Standards and scope controls

Keep FSGIM as the umbrella where applicable, BACnet as the owner-selected working surrogate, and explicit OPC UA DI/BEDES/BuildingSync mappings. Formal FSGIM access must not block work that can be justified from available mappings; do not claim formal equivalence beyond reviewed evidence. MCP/A2A specialist integration is the delivery path. WSDL/SOAP/XML qualification is conditional on a selected peer, not a requirement to build a native general-purpose standards toolchain. Preserve applicable ISO currency/country provenance and edition compatibility.

ChirpStack/LoRaWAN and the BACnet MQTT wrapper must have explicit ownership/provenance and telemetry/control boundaries. No MQTT ACK or specialist self-attestation establishes actuation completion. The broker inbox, Source state and audit stores remain separate transactions with HOLD/readback/reconciliation rather than an inferred distributed commit.

## Immediate next three deliverables

1. **G0 closure matrix:** recover existing execution/disposition evidence and classify each residual item as implementation, integration, review or admission work. Name the responsible role and evidence needed for closure. Refresh stale present-tense status overlays without altering signed/hash-bound records.
2. **G2 native-Source vertical slice:** take the now-qualified receiver fixture contract to actual current-source native Sources/TTL and PE-to-RE behavior, first in one isolated lane, then all five voters. Include cold-start, missing/replaced Sources, lease expiry and restart; publish explicit measured parity and known limits.
3. **G3 operating-loop slice:** join the authenticated specialist proposal to independent authorization and the existing BACnet execution/readback path in that same candidate. In parallel, finish AC33 review and prepare qualified factor/RAG inputs for G4.

These deliverables move existing components toward acceptance. Do not create another nominal proof baseline in place of closing the required general acceptance and admission gates. No completion date or percentage is asserted: resource/owner assignments and the G0 evidence reconciliation are needed for a credible schedule.
