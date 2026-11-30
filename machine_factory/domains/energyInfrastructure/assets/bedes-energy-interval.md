# BEDES electricity intervals

The [adapter](../tools/project_bedes_energy.mjs) composes the existing offline
SunSpec 203 counter decoder and interval evaluator with the audited BEDES
Resource=Electricity, Resource Value and Unit Of Measure=Wh identifiers. Start
and end terms identify the interval endpoints. This is a project composite,
not a claim of normative IEEE/IEC/FSGIM property equivalence.

The [binding profile](bedes-energy-binding.json) pins the BEDES audit, meter
profile and [output schema](bedes-energy-interval.schema.json). The reproducible
builder and package verifier detect drift. The selected PCC Meter asset,
FSGIM function projection, accounting boundary, source labels, counter epoch,
interval times and abstract OPC UA DI facet survive projection. Both actual
serialized counter blocks and the model source carry SHA-256 evidence. Hashes
and identity labels do not authenticate a device or trusted clock.

Import and export remain separate nonnegative exact decimal Wh values. They
are counter differences, not instantaneous power or lifetime energy totals.
The direction convention is the existing explicit project PCC convention;
BEDES Forward/Reverse and Site/Source are not inferred. No resource view is
added to facility net energy. Zero differences between valid nonzero counters
are valid zero energy; missing counter values never become zero.

The existing evaluator checks source pins, selected Meter identity, same source
and epoch, exact scale, UTC time order, duration, freshness, quality and counter
continuity. Structural errors reject the request. Unusable intervals return
null import/export with reasons. The output schema rejects ineligible numeric
values, eligible nulls, reasons on eligible intervals, negative deltas and
carbon/control claims. Freshness uses the explicit synthetic evaluation clock.

Carbon intensity remains null: no emissions factor is supplied, and the BEDES
premises Emissions Intensity term is not relabelled as electricity carbon
intensity. Runtime DI instantiation, authenticated Modbus peers, native Source
writes and operating authority remain unimplemented by this adapter. Inputs
are limited to 64 KiB and identity labels to 256 characters. No network/model
calls occur. CLI success means projection completed; inspect `dataEligible`.

Reproduce from the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_bedes_energy_binding.py
node machine_factory/domains/energyInfrastructure/tools/project_bedes_energy.mjs \
  machine_factory/domains/energyInfrastructure/assets/meter-energy-interval.json
node --test machine_factory/domains/energyInfrastructure/tools/test_bedes_energy.mjs
```

This advances EI04/EI09 preparation. All 43 integrated acceptance cases remain
NOT_RUN; domain admission remains unperformed. Voltage/current/frequency and
carbon factors still require their own reviewed bindings.
