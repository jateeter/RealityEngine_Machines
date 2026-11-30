# Typed BEDES active-power observations

The [projection adapter](../tools/project_bedes_power.mjs) now turns the existing
source-bound active-power snapshots into typed BEDES composites. This is the
first executable attribute binding from the BEDES audit: **active power only**.
Voltage, current, frequency, energy and carbon need their own reviewed native
point bindings; they are not accepted by relabelling a power sample.

## Binding and data semantics

The [reproducible profile](bedes-power-binding.json) pins the attribute audit,
input snapshot schema and [output schema](bedes-power-observations.schema.json).
It binds the exact BEDES Power Metric, Power, Power Metric Value, Unit Of Measure
and W identifiers from the audited dictionary cohort. The output carries:

- asset and FSGIM function-projection IDs and accounting boundary;
- the source identity labels, observation/receipt/evaluation times and quality;
- the native OPC UA DI class facet, still abstract and not instantiated;
- exact decimal watts with the existing project's net-import-positive convention;
- eligibility and reasons, separately from source authentication;
- profile, audit and projection digests, plus serialized-readback evidence where
  the SunSpec wrapper actually decoded a block.

BEDES Forward/Reverse are not automatically equated to import/export. This adapter
preserves the existing explicit project polarity. It does not add conversion-chain
views to the PCC measurement. The source labels and hashes establish consistency,
not authenticated hardware, a trusted clock or operating authority.

The existing snapshot validator checks allowed paths, projection/source hashes,
asset/function/boundary alignment, complete accounting-view coverage, duplicate
source points, units, exact scaling and time ordering. Structural/context errors
reject the whole request. BAD/UNKNOWN or stale readings remain in the typed result
with null values and reasons; eligible peers retain their individual results.
There is no zero fallback. Output-schema conditions reject contradictory quality,
eligibility and numeric values. The supplied evaluation clock is the explicit
synthetic fixture clock, not an assertion of current physical freshness.

## Serialized SunSpec composition

`projectBedesSunSpecReplay()` first invokes the existing selected model 103/203
byte decoder and replay checks. It then composes those decoded values with the
pinned generic snapshot and the BEDES adapter. Each actually decoded observation
carries the model ID, pinned source-model digest and register-block digest.
Other views remain clearly marked PROJECT_SNAPSHOT; they are not given fabricated
readback evidence. Missing/unimplemented register values stay null.

This uses real serialization/decoding software against synthetic byte vectors.
It performs no Modbus network exchange, reads no actual device and writes no
native RE/PE Source. DI facets remain draft metadata rather than OPC UA nodes.

## Reproduction

From the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_bedes_power_binding.py
node machine_factory/domains/energyInfrastructure/tools/project_bedes_power.mjs \
  machine_factory/domains/energyInfrastructure/assets/power-snapshots/ref01_connected.json
node --test machine_factory/domains/energyInfrastructure/tools/test_bedes_power.mjs
```

The CLI consumes a snapshot. The separate JavaScript export accepts the existing
`assets/sunspec-power-replay.json` fixture. Inputs are bounded to 64 KiB/32 samples;
there is no implicit model call, external schema fetch or source-path discovery.
Input data remains unchanged. CLI success means mapping completed; inspect
`allDataEligible` and each observation's `dataEligible`. Control remains DENY even
when every value is eligible for further data evaluation.

## Acceptance boundary

This advances EI04 attribute bindings and EI09 normalization preparation. It is
not a native Source bootstrap, authenticated peer integration, completed device
profile, normative FSGIM equivalence or accepted-domain deployment. The profile
and schema are checked by package verification and source/semantic mutation tests.
All 43 integrated cases remain NOT_RUN; admission remains unperformed.
