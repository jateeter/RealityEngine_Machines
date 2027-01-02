# TN2387-01 and TN2387-02 implementation start

Target: V0.0.4. V0.0.3 remains closed; CI #1267 remains on hold; remaining Mosquitto work stays open. Owner authorized roadmap publication and beginning these tasks. This is not profile approval, execution qualification or certification.

## TN2387-01 — initial claim baseline

[Successor profile](../assets/cts-integration-profile-v004.json) preserves the historical profile hash and bytes. [Initial matrix](../acceptance/tn2387-01-claim-matrix.json) covers all 13 numbered CS01 §14.2 declarations with decisions, accountable roles, required tests and explicit empty evidence. Numbered locators were checked against the [published CS01 text](https://docs.oasis-open.org/energyinterop/ei-cts/v1.0/cs01/ei-cts-v1.0-cs01.html). These are declaration-level rows, not a finished payload/type/multiplicity crosswalk.

Initial review identified missing precision: mandatory coverage of §§2.4/2.5 must be explicit; Quote is within Negotiation rather than a complete standalone normative facet; reference-data coverage includes Instrument Data and §§12–13; Delivery-stream support is a project selection, not a requirement imposed by declaration 2. Successor metadata records these distinctions without rewriting the predecessor. All verification remains PENDING.

Next: enumerate operations/payloads for each selected facet; pin authoritative editions and normative machine-readable dependencies; compare CSD3 reference behavior and CSD06 against CS01; choose supported multiplicities and warrant behavior; complete type-level test vectors and owner profile disposition. No edition equivalence is assumed.

## TN2387-02 — reproducible runtime contract

[Readiness contract](../acceptance/tn2387-02-runtime-readiness.json) records frozen-input requirements, coordinated window, Source identity/epoch joins, dimensions, memory/retention budgets and fresh-run gates. All gates remain false. Earlier Go/Rust observations are partial diagnostic evidence, not a completed qualification run; reset/read-failure causes remain unresolved.

The new read-only `tools/tn2387_runtime_preflight.py` checks presence of capture fields, release/free-port constraints and capacity coverage. Capacity slack is permitted; undersizing is refused. Five regressions cover those distinctions, missing window/identity evidence, invalid dimensions and release controls. This is only a structural intake check: it does not authenticate a window receipt, validate hash/digest contents, prove identity, or qualify execution. Fixture inputs are never runtime evidence.

No runtime was started, stopped, resized or reconfigured for this work. Claude has an active offline static re-index proposal (Machines #612); pin the actual tested address-layout hash and requalify after any adopted migration. CI #1267 is not a prerequisite.

Next: acquire a coordinated execution window; capture and independently validate actual source/image/configuration/layout/cohort pins and resource budget; resolve or bound restart behavior; run the declared profile with complete observations. A genuine completed run, reviewed provenance and independent checks are still required before TN2387-02 acceptance.
