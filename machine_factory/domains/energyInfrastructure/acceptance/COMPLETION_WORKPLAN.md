# Energy Infrastructure completion for release v0.0.4

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

This is the active completion plan for **EI01–EI24**, not a suite-wide release
plan. The target is authentic simulation-backed admission and immutable domain
publication. Every required hardware role is simulated. Generic/template assets
are permitted in every case. Required class coverage is defined by the applicable
standards; independent human admission review and genuine software evidence remain
mandatory. No required case or issue is silently deferred.

## Current baseline

GitHub readback on 2026-12-02 confirms EI01–EI03 closed on `release-v0.0.3`.
The umbrella #264 and open EI04–EI24 (#268–#288) are now assigned to
[`release-v0.0.4`](https://github.com/jateeter/RealityEngine_Machines/milestone/2),
following the [recorded owner ruling](https://github.com/jateeter/RealityEngine_CI/pull/952#issuecomment-7353384086)
that Energy Infrastructure is outside the suite's V0.0.3 scope.
The planned domain-package version remains 0.0.3; moving the suite milestone does
not authorize renumbering package contracts, source receipts or historical evidence.
These are dated observations, not claims of admission. Original issue and phase
files retain their historical planning content; the
[completion workplan](completion-workplan.json) supplies current next actions and
dependency order. GitHub remains the authority for subsequent issue state.

The source-derived catalogs contain 112 SunSpec models, 58 OPC UA DI types,
57 STIX schema types and 11 TAXII resources/supporting records. They do not
establish complete normative class coverage. All 47 standards still require
completed coverage receipts, all 19 generic role templates lack complete simulator
bindings, and the original 43-case planning baseline retains NOT_RUN. The separate indexed
candidate history records five historical passes pending review and 38 blocked
cases. [The current reconciliation](EVIDENCE_RECONCILIATION.md) preserves both
views and maps recent native evidence without promoting partial probes to case
acceptance. GitHub readback on client date 2026-12-05 confirms EI01-EI03 closed and
EI04-EI24 open; the older dated observations below remain historical.

## Authoritative umbrella while sources are acquired

The owner will attempt to obtain non-public standards. Meanwhile use ASHRAE
FSGIM as the authoritative umbrella where applicable, under
[the authority policy](../assets/fsgim-authority.md). Continue independent
implementation with available sources and preserve explicit uncovered
standards-specific requirements. This does not waive EI04 coverage or assert
normative model equivalence. The owner has confirmed BEDES/BuildingSync as the DOE reference. Pin its
dictionary/schema versions and rights and verify the FSGIM/DI crosswalks before
qualified adoption. ASHRAE 223 remains a researched alternative, not the selected
reference.

## Execution order and exit gates

1. **EI04:** use the [BEDES attribute/metric mapping audit](../assets/bedes-attribute-mappings.md)
   first to complete the field-level crosswalk; bind the results to FSGIM/DI
   templates and record genuinely uncovered source requirements. Complete the
   class-to-template matrix and every applicability/taxonomy disposition.
2. **EI05–EI07:** freeze selected profiles, numeric safety envelopes, independent
   protection and deterministic security/risk behavior.
3. **EI08–EI11 and EI14:** author the separate candidate, connect real adapters and
   native Sources, enforce typed commands, persist readback/recovery and complete
   independent energy/carbon oracles.
4. **EI12–EI15:** connect scoped agents and qualified model/RAG interactions, enforce
   confidentiality/provenance, and qualify crypto and software artifacts.
5. **EI16–EI18:** run every integrated/adversarial case and verify every required
   simulated-hardware counterpart and profile. Preliminary models must be available
   before the suites; final EI18 closure uses their observed results.
6. **EI19–EI24:** stage exact sources, execute the official runner/native regression,
   obtain independent tested-head review, finalize admission, publish the immutable
   domain package, and demonstrate recovery/requalification.

Independent implementation can advance while source access is pending. It cannot
be used to assert closure of a missing prerequisite or to turn component tests
into integrated acceptance results. The fifteen-working-day target is provisional
until source access, implementation effort and reviewer availability are resolved.

## Source-access observation

On 2026-11-29 the official ASHRAE repository's
[Standard 201 listing](https://data.ashrae.org/standard201/) identifies the model
archive and license. A verified TLS 1.3 request for
`https://data.ashrae.org/standard201/fsgim2016model.zip` returned HTTP 403 and an
HTML response, not a model ZIP. The license request returned HTTP 200; SHA256
`1e4936eceaa731286cbe2b57a3bb2c396e40136b10fc19f32d649815e81e032e`
matches the retained `intake/fsgim-context/ASHRAE-Model-License.txt`. No challenge
response was retained as a model, and no archive/equivalence claim changed. The
local 2012 review draft remains restricted, unindexed and unused for normative
assertions. Exact licensed IEEE/IEC/ASHRAE sources or an authorized library
connection remain a source-owner dependency for EI04.

## Diagnostics

```bash
python3 machine_factory/domains/energyInfrastructure/tools/report_completion.py
```

The reporter verifies issue/dependency/case/standard/template coverage and lists
remaining source gaps. Its `planIntegrity: PASS` means the checklist is internally
consistent. It does not fetch live issue state, authenticate evidence, grant
approval, or certify domain readiness. The official admission workflow remains
the acceptance authority; closing a GitHub issue alone cannot substitute for it.

## Command transaction architecture decision

The owner-approved [command transaction decision](../assets/command-transaction-decision.md)
retains local authority serialization and durable intent/reconciliation for the Energy addition, now scheduled under
`release-v0.0.4`.
Complete local integrated acceptance first and specify receiver-enforced remote
fencing before extending execution to simulated remote peers. Distributed
transaction infrastructure requires a new explicit multi-store invariant and
owner-approved scope. This does not reduce any EI01–EI24 obligation or waive any
of the 43 required cases.
