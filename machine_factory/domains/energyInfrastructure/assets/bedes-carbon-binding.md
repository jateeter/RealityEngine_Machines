# BEDES emissions-factor composition

The [adapter](../tools/project_bedes_carbon.mjs) composes the typed BEDES
Electricity intervals with the existing synthetic imported-electricity ledger.
It binds the audited BEDES Emissions Factor, Emission Gas Type=CO2e and Unit Of
Measure=kWh identifiers. The BEDES factor's source unit is kg/unit; the explicit
project composite uses kgCO2e/kWh. Input gCO2e/kWh is divided by 1,000 using
exact decimal string arithmetic, without floating-point rounding. The
Emissions Factor Source constrained list is not assigned a fabricated UUID:
provider ID/revision remain project provenance labels.

The [profile](bedes-carbon-binding.json) pins the BEDES audit, electricity
binding/schema and [output schema](bedes-carbon-ledger.schema.json). The
reproducible builder and package verifier detect drift. Each row includes the
actual offline SunSpec-decoded energy result, FSGIM Meter and abstract OPC UA DI
context, plus factor source value, converted usable value, gas, issue/expiry
times, quality, rights and revision. SHA-256 digests cover the factor and input
JSON.stringify representations; these are representation-sensitive consistency
evidence, not signatures or authenticated provider revisions.

Only the existing evaluator's complete synthetic basis is supported: CO2e,
synthetic GWP basis, direct attributional average, location-based reporting,
imported electricity at PCC, synthetic observation/geography/provider and fixture
rights. Every factor must match the exact energy interval and accounting basis.
Publication is retrospective, at or after interval end and no later than report
evaluation. No forecast, marginal, market-based, lifecycle, different-gas,
real-provider or consumption-boundary equivalence is inferred.

Import and export remain separate; there is no export credit. The existing
ledger performs exact rational accounting. For the fixture, 1.25 kWh at
100 gCO2e/kWh and 3.75 kWh at 400 gCO2e/kWh produce 1,625 gCO2e over 5 kWh,
therefore 325 gCO2e/kWh. The typed row factors are 0.1 and 0.4 kgCO2e/kWh.
This is a project imported-electricity ratio, not the BEDES premises Emissions
Intensity term (floor-area denominator) or Emissions Flow Intensity term.

Missing, expired, bad or unknown factors and unusable meter intervals hold the
row's converted factor value as null with reasons and hold all aggregate
quantities. Original factor values remain visible as evidence, not eligible
accounting inputs. Known zero factors remain usable. Zero imported energy gives
zero allocated emissions but null intensity with UNDEFINED_ZERO_IMPORTED_ENERGY.
The output schema rejects held numeric aggregates, eligible null factors,
contradictory quality/status and false authority claims. The evaluator, rather
than JSON Schema alone, verifies arithmetic, continuity and time relationships.

Inputs are bounded to 1 MiB/100 rows and row/revision labels to 256 characters;
embedded meter inputs retain their own bounds. No network/model call, native
Source write, runtime DI instantiation or operating authority is introduced.
Provider identity, rights, uncertainty, real GWP vintage and revision authenticity
remain unqualified. All values and the evaluation clock are synthetic fixtures.
This advances EI04/EI09/EI14 preparation; all 43 integrated cases remain NOT_RUN.

Reproduce from the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_bedes_carbon_binding.py
node machine_factory/domains/energyInfrastructure/tools/project_bedes_carbon.mjs \
  machine_factory/domains/energyInfrastructure/assets/import-carbon-ledger.json
node --test machine_factory/domains/energyInfrastructure/tools/test_bedes_carbon.mjs
```

CLI success means mapping completed; inspect dataEligible and intensityStatus.
