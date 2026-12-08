# Complete declared nominal BACnet asset inventory — 8 December 2026

The owner requested completion of asset models next. The [BACnet provider implementation](https://github.com/jateeter/localBACnetSstack/commit/1fb3fa7a9f09640b0664c68deeac1e74bde03db0) now supplies a coupled nominal reduced-order model and generic template for every one of the sixteen declared kinds, grouped into the ten working-surrogate families. Formal FSGIM text access was not a prerequisite. This is completion of that declared nominal inventory, not a claim that every normative equipment class or physical operating mode is qualified.

| Asset kinds | Actual modeled behavior |
| --- | --- |
| PCC, meter | Directional facility import/export power and accumulated energy; passive meter does not duplicate demand |
| Critical, flexible load | Nonnegative demand, bounded signed flexible setpoint, owner-profile schedule derating |
| PV, inverter | Irradiance, curtailment separated from conversion loss, explicit DER/inverter link, power/rating/enable constraints |
| Electrical storage | Bidirectional dispatch, charge/discharge efficiency, stored energy, reserve and upper-SOC limits |
| EV, EVSE | Unique battery/charger relationship, connected session, target capacity, charger losses, no duplicate bus demand |
| HVAC | Bounded heating/cooling, COP and ambient exchange, zone capacitance, envelope losses, thermal timestep stability |
| Thermal storage | Signed charge/discharge, capacity limits, charging COP, standing loss and passive evolution during disconnection |
| Transformer | Explicit series losses, power envelope, import/export accounting boundary |
| Breaker, protection | Whole-bus isolation, latched modeled kW trip, command refusal, no invented island supply or battery drain |
| Controller, clock | Immutable approved periodic schedule with exact boundary integration; logical time and step sequence distinct from UTC |

The pinned provider contains [the model contract](https://github.com/jateeter/localBACnetSstack/blob/1fb3fa7a9f09640b0664c68deeac1e74bde03db0/integration/realityengine/asset-model-contract.json), `all-assets-profile.json`, `all-assets-manifest.json`, reproducible `build_asset_template.py`, and independent hand-derived `test_asset_models.py` oracles. There are 49 explicit numeric observations, mapped across three balanced devices into a private 128-cell native PE. Model/source hashes bind durable recovery; changed bindings refuse old private state without automatic migration or reset.

Validation: the initial model delivery passed 87 provider unit tests; the linked battery/inverter follow-up passes 88. Template drift and surrogate/header checks pass. The follow-up distinguishes inverter-only conversion loss from the complete battery-path rollup in both directions; these overlapping scopes must not be added. [CI #1015](https://github.com/jateeter/RealityEngine_CI/pull/1015) records seven passing actual native all-asset cases, independent initial/post-dispatch PCC values of 8.276896 kW and 4.156724 kW, signed scripted effects, EV/inverter disable, fail-closed breaker quality and exact owned Source retirement. The existing service/operator/Source/control/SC regression also passes. Initial freshness and local SQLite concurrency failures and their repairs are preserved in the CI evidence, rather than waived. The five-second Source TTL remains unchanged.

Native observations use read-only Analog Inputs with explicit semantics; this does not qualify native BACnet Schedule, Calendar or Output object services. New actuations are model capabilities tested by a signed scripted harness. Existing MCP actuation remains storage-only: per-asset independently authorized MCP/A2A adapters and live specialist qualification are separate work. The C++ PE is an existing hashed binary, not freshly built; full cold-started universe, actual PE-to-RE and current-source all-engine evidence remain outstanding. Wider physical fidelity, grid-forming, relay coordination, carbon-intensity attribution, certification and admission remain unclaimed.

No AC01 condition or reviewer receipt is changed by this implementation record. All twelve OPEN execution/dependency requirements retain their own evidence and decision gates.

The final [source-pinned model evidence](https://github.com/jateeter/localBACnetSstack/blob/1fb3fa7a9f09640b0664c68deeac1e74bde03db0/integration/realityengine/all-asset-model-evidence.json) records another passing seven-case native all-asset rerun after the converter follow-up, exact source/report/binary hashes and the corrected oracle-fixture finding. Fork PRs #5 and #6 are merged.
