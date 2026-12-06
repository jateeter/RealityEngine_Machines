# Coupled electrical plant and operating-service candidate

Select `--dynamic-ramp --electrical-coupling --operating-service` on the existing
explicit TEST_ONLY native runner. This selects source-pinned journal **1.3.0**;
held 1.0/1.1 and uncoupled dynamic 1.2 histories remain distinct. All hardware
remains simulated, parameters await engineering review, and operating control
remains DENY. Successful partial execution still exits 2 for the full-case gate.

## Electrical model and independent solver

The [electrical profile](ac01-electrical-profile.json) declares a balanced
three-phase RMS-envelope network: phase-grid voltage 240 V, per-phase feeder
resistance 0.24 ohm, equivalent bus capacitance 0.25 F and a 50 ms frequency
tracker. These generic values are not attributed to standards or manufacturers.
The model is a reduced envelope, not an electromagnetic switching, unbalanced
network, inverter-control or arc model. Engineering fidelity remains unapproved.

For phase RMS voltage V and grid phase voltage Vg, the facility PCC power is
`3 V (Vg - V) / Rphase`; feeder dissipation is `3 (Vg - V)^2 / Rphase`.
Capacitor energy obeys `d(C V^2 / 2)/dt = Ppcc + Ppv + Pstorage - Pload`.
The declared storage slew supplies Pstorage. The stable high-voltage root is used
only after numerical convergence is checked before a long constant-power hold.
PCC meters measure the facility-side boundary; upstream feeder losses are
reported separately and are not silently allocated to a carbon ledger.

[JavaScript](../tools/electrical_network.mjs) integrates voltage at 1 ms and
directional PCC energy by sampled quadrature. [Python](../tools/ac01_electrical.py)
independently integrates capacitor energy at 2 ms with RK-stage quadrature.
The independent checks compare voltage, directional energy, raw cumulative
meters and voltage/current/power coupling at all 110 observed points. Numerical
network integrals are explicitly separate from exact storage-energy fractions.
Counters floor cumulative network energy to 0.01 Wh after removing roundoff at
0.000001 raw counter unit; residual energy is retained, not reset each command.

The collector explicitly selects the pinned REF01_COUPLED healthy-network oracle (0–9 A, 237–241 V phase, 410–418 V line, 59.9–60.1 Hz). It is a separate declared fixture profile; the original narrow steady-fixture oracle remains its own profile. Unknown quality and out-of-range signed values still hold, and an oracle report from another profile cannot be substituted.

Electrical A/PhV/PPV/Hz meter fields now come from the model. The Source snapshot
does not overlay nominal fixture voltages/frequency in coupled mode. Protection
readings use those actual simulated meter values and the actual storage state.
Unknown frequency after island isolation stays UNKNOWN, not an invented zero or
nominal frequency. Stored-energy loss and counter quantization remain explicit.

## Protection and PCC contacts

After command owners stop, the journal applies a declared grid-frequency change
to 61 Hz for 100 ms. The model's frequency tracker produces the actual signed
fault reading; the test does not overwrite a sensor's frequency field. A real
durable relay evaluation must latch OPEN before the coupled trip is recorded.

The simulated series protective contact opens after 5 ms; the PCC mechanical
contact opens after 100 ms. A stuck-closed PCC pole is reported as CLOSED even
when the separate series contact has isolated the grid. Actual modeled PCC
current/power then become zero. Grid-following DER is disabled on isolation and
capacitor energy supplies the load until undervoltage release at 200 V. Critical
load service and unserved energy are recorded; continuity is never inferred.
Both contacts, the frequency event and electrical response reconstruct from the
durable journal. No physical actuator is exposed or physical operation asserted.

## Operating Source/action lifecycle

The [service contract](ac01-operating-service.json) binds the logical REF01 PCC
Source, the actual native observation candidate, input block and concrete
governed storage action. It uses an isolated C++ native PE Source of kind sensor,
with a native Source ID scoped by writer revision and a 1,000 ms TTL. It does not
activate the older inactive constant Source-body drafts or reserve space in an
accepted running universe. The deployed-domain/corpus admission step is separate.

[The service](../tools/operating_service.py) retains transitions
PROVISIONED → ACTION_PENDING → ACKNOWLEDGED → RETIRED. Provisioning inspects the
actual PE Source; it must be inactive until authenticated ingress. Action start
requires the actual active Source, live writer scope and consumed, signed utility
request. Completion requires the matching real command-intent ACK and committed
plant readback. Source expiry is measured using the native PE's TTL behavior;
another native simulation attempt must refuse, then the Source is actually
deactivated/removed and its absence read back. One unfinished service scope blocks
another provisioning attempt until explicit retirement or reconciliation.

This lifecycle is joined to each actual command owner. C++/Lisp/Scala plus the
required non-voting Rust/Go still qualify the command in the regression harness;
the isolated C++ Source lifecycle is additionally inspected, not fabricated from
caller status flags. It is a functional operating-service candidate, not accepted
domain activation, a production deployment or independent admission approval.
The utility peer remains the authenticated synthetic project framing; this is
not an OASIS Energy Interoperation wire-conformance claim.

Plant, service and intent logs remain separate transactions. A pending or
uncertain action is not retried automatically. Retirement cannot turn a missing
ACK into success. No model verdict, caller approval flag, expired Source or
restored process can mint a command capability. Production engineering review,
full protocol qualification and corpus admission remain explicit outstanding work.
