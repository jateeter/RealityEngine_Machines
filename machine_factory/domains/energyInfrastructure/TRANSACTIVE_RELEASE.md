# Transactive addition for release v0.0.4

Suite milestone: `release-v0.0.4`, following the owner scope ruling linked in the
[completion plan](acceptance/COMPLETION_WORKPLAN.md). The transactive plan version
0.0.3 remains its existing package identity; this is not a package-version bump.

The approved functional target is the complete simulation-backed local-market lifecycle. This extends the existing EI01–EI24 workplan and all 43 required cases; it does not narrow them. All required hardware is simulated and generic templates remain permitted. Real software, independent expectations and authentic admission evidence remain mandatory.

## Authoritative plan and contracts

- [Release stages](acceptance/transactive-release-workplan.json) define nine increments, dependencies, required evidence and existing EI issue ownership. [The parent workplan](acceptance/completion-workplan.json) cross-references those stages.
- [CTS integration profile](assets/cts-integration-profile.json) freezes the project-defined JSON/HTTPS binding, separate selected EI XML services, complete local-market scope and 13 pending CTS declarations. This is a design baseline, not a standardized OASIS binding or a conformance claim.
- [Source baseline](assets/transactive-source-baseline.json) records exact owner-supplied document bytes, authority status and outstanding import/rights/version work. PDFs remain in owner-controlled intake; copying or indexing them has not been authorized by these receipts.
- [Participant schema](schemas/transactive-participant.schema.json) and [fixture](examples/transactive-participant.json) cover project-local driver/policy inputs only. They do not implement complete CTS wire payloads.

The participant projection enforces owner veto, driver identity/revision and interval binding, safe integer Wh quantities and owner flexibility caps. Its output uses an allowlist to omit device identity, meter/topology, policy IDs and credentials. It creates no commitment, writes no Source and always denies control. The projection remains a local simulation component, not a market endpoint or actual PE expiry mechanism.

## Source authority and architecture

Use FSGIM where applicable, preserve OPC UA DI native identity and BEDES/BuildingSync attribute mappings, and add market facets. CTS CS01 is the adopted semantic target; NIST notes refer to CSD06 and EML declares CSD3. Their crosswalk and exact normative multiplicities remain unresolved. EI nonbinding Quotes and CTS Indicative/Actionable Quotes require distinct types. Finalized transactions are immutable; corrections use linked compensation.

Participant boundaries are energy driver → private owner policy → Market User Agent. The Engine matches; the Operator has separate reliability authority; the execution gateway independently checks grants, feasibility, revisions and expiry. Discovery grants no operating authority. Price is neither protection nor carbon evidence.

## Deferred reference build and current blockers

[The pinned NIST reference](assets/nist-reference-build.json) was acquired into an isolated temporary checkout at commit `fcf736dcbdb93fe63fc61a0a97c198f48db9f76e`. No software was installed or federates launched. The read-only preflight reports Maven missing, Java represented only by the macOS launcher, and GridLAB-D missing. Portico/UCEF dependencies and dependency versions are unqualified. The reference README documents a GridLAB-D server-mode shutdown crash; this is not accepted as successful release behavior.

The owner has deferred NIST HLA/UCEF/GridLAB-D/FRC execution to a possible later Intel Mac. Running that reference stack is not required for current work or the target release. Its dependency preflight is historical reference-reproduction evidence, not a release blocker. No reference software or VM provisioning is authorized or needed by this decision. The NIST publications and independently derived numerical/lifecycle oracles still guide the RealityEngine implementation. Actual versioned simulator/controller software and independently validated closed-loop meter/grid behavior remain required. Execution validity is also blocked: the native C++ rehearsal retained prior ELIGIBLE output on unmatched input. Market expiry does not invalidate that state. Actual PE composition must independently enforce validity before activation.

## Validation and release rules

Run from this package directory:

```bash
node --test tools/test_transactive_participant.mjs
python3 -m unittest discover -s tools -p 'test_transactive_release.py'
python3 tools/verify_transactive_release.py
```

The optional `tools/probe_nist_reference.py --source /path/to/pinned/FlexibleResourceController` remains available for later reference reproduction and returns exit 2 for missing prerequisites. Even a clean source/tool preflight cannot establish a successful build, transport qualification or interoperability. Stage R01 is not complete merely because its source hashes exist, and R02 is not complete merely because local driver/policy projection tests pass.

All 43 integrated cases remain NOT_RUN. Authentic review, the milestone's RC5 prerequisite receipt, native voter/follower evidence, immutable deployment, rollback and requalification remain release gates. No live tariffs, money transfers, customer commissioning or physical equipment certification are included.

## Supporting analyses

- [OASIS review](reports/OASIS%20Energy%20Interoperation%20support.md)
- [TN 2384 analysis](reports/NIST%202384%20infrastructure%20roadmap.md)
- [TN 2387 refinement](reports/NIST%202387%20roadmap%20refinement.md)

These are reviewed planning inputs. The JSON stage/profile contracts above record adopted decisions. Reference reports do not mark work complete or override the parent acceptance requirements.
