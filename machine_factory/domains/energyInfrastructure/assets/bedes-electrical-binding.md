# BEDES electrical point observations

The [adapter](../tools/project_bedes_electrical.mjs) decodes four selected
SunSpec 203 points into the BEDES Power Metric / Power Metric Value / Unit Of
Measure composite, retaining distinct native measurement references:

| Native point | Measurement | Unit | Synthetic fixture value |
| --- | --- | --- | ---: |
| A | Total AC current | A | 12.5 |
| PhV | Average line-neutral voltage of active phases | V | 230 |
| PPV | Average line-line voltage of active phases | V | 400 |
| Hz | AC frequency | Hz | 60 |

The [binding profile](bedes-electrical-binding.json) pins the audited BEDES
cohort, exact source-model bytes and source receipt, point definitions, offsets,
scale definitions and input/output schemas. BEDES Input Voltage (a lighting
rating) is not used. Voltage reference is carried explicitly; neither voltage
is substituted for the other or inferred from a square-root conversion.
Individual phase measurements and phase availability are not verified here.

The [reading contract](electrical-meter-reading.schema.json) allowlists the
existing generic/connected function projections before reading a supplied path.
The selected asset must be the facility PCC Meter, with its FSGIM function
projection and abstract OPC UA DI facet intact. Source labels, observation,
receipt and explicit evaluation times remain visible. UTC ordering and the
selected freshness bound are checked; the clock remains synthetic. The complete
block header/length, big-endian signed int16 values, scale factors and supported
scale range are checked against the source-bound profile. Outputs retain the
raw point and scale, exact decimal values and actual register-block digest.
Digests establish consistency, not hardware identity or source authentication.

The project holds missing points/scales, BAD/UNKNOWN quality, stale readings and
negative voltage/frequency magnitudes as null values with reasons. Missing
values never default to zero. Independent points remain usable when a peer
point is missing; a shared missing voltage scale holds both voltage views.
Signed current follows the native source encoding and is not equated to
import/export direction. Zero frequency is a decoded observation, not proof
that energization, synchronization or reconnection is safe. No safety operating
threshold, phase balance, power factor or protection qualification is inferred.

The [output schema](bedes-electrical-observations.schema.json) fixes all four
point identities, aspects, BEDES identifiers and units and rejects contradictory
eligibility/value/quality states. Input is bounded to 64 KiB, with identity
labels bounded to 256 characters. No arbitrary unit or point relabelling is
accepted. Reproducible generation is checked by package verification.

Reproduce from the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_bedes_electrical_binding.py
node machine_factory/domains/energyInfrastructure/tools/project_bedes_electrical.mjs \
  machine_factory/domains/energyInfrastructure/assets/electrical-meter-reading.json
node --test machine_factory/domains/energyInfrastructure/tools/test_bedes_electrical.mjs
```

CLI success means projection completed; inspect allDataEligible and per-point
reasons. This is actual decoding software against synthetic serialized data,
without a Modbus network peer, physical device, native Source write or runtime
DI node instantiation. Control remains DENY. This advances EI04/EI09 preparation,
not standards conformance, engineering acceptance or domain admission. All 43
integrated acceptance cases remain NOT_RUN.
