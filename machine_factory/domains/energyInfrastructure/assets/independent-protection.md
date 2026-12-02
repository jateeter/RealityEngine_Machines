# Independent simulated protection prerequisite

EI06 now has a separate discrete-sample protection model and a protected durable
storage adapter. The Python relay imports neither the proposal screen nor its
predictions. It evaluates explicit synthetic measurements and computes its own
held-interval energy and PCC power bounds using Decimal arithmetic. The
[generic profile](generic-protection-profile.json) is PENDING engineering review;
its limits are arbitrary reproducible scenario parameters, not IEEE/ASHRAE/OEM
settings or accepted operating limits.

The profile declares voltage in V, frequency in Hz, energy in kWh and AC storage
discharge-positive power in kW. Its voltage range 207–253 V, frequency range
59.5–60.5 Hz, 10 kWh capacity, 3 kWh reserve, 4 kW storage bound, 3 kW step bound
and 6/2 kW import/export bounds are generic assumptions. The 900-second interval,
fixed efficiencies and constant load/PV assumptions match the current component
scenario so independently coded predictions can be compared. Shared assumptions
remain a common-mode limitation requiring engineering review.

## Relay behavior

Fresh, state-bound GOOD measurements inside the declared envelope may permit
further simulated dispatch. Unknown, stale, future or mismatched measurements,
regressed evaluation time, inconsistent power readback, lost controller/comms,
or an unsafe requested setpoint hold new discretionary dispatch. Unknown or stale
measurements produce no numeric prediction and cannot become healthy zeros.

Out-of-range usable voltage, frequency, stored energy or measured storage/PCC
power latches a TRIPPED state. Later nominal input cannot clear that latch. A
trip demand can still be calculated when controller and communications availability
are false; it does not depend on an AI/model or authorization callback. This
process-local model has no reset API. Creating a new process/object is not an
approved recovery procedure, and durable trip-state/requalification remain open.

The protected adapter evaluates this relay under the existing plant writer
transaction both before solver evaluation and before commit. Early refusal avoids
STEP evaluation; a newly observed fault after evaluation rolls back candidate
plant state. Controller authorization is never called for a protection refusal.
An authority reservation can be supplied through the existing adapter contract.
Sensor providers must not reenter the same plant store while its writer lock is
held. Providers and the explicit evaluation clock are trusted test-fixture code;
caller labels do not establish authenticated independent measurement.

## Executable evidence and remaining acceptance

Run from the repository root:

```bash
PYTHONPATH=machine_factory/domains/energyInfrastructure/tools python3 -m unittest \
  test_independent_protection test_protected_storage_adapter -v
```

Tests cover independent charge/discharge predictions, inclusive limits, trip
latching, unknown/stale/time-regressed readings, readback consistency, unsafe
commands and protection evaluation during controller/comms unavailability. Actual
private durable-plant tests apply a healthy discharge to 4.375 kWh, deny excessive
power before STEP evaluation and roll plant state back on a frequency fault
introduced before commit.

This is discrete logic and actual component software execution. The availability
flags are synthetic stimuli, not measured process/network failure. No relay opens
a breaker, changes the plant's electrical mode, continuously monitors a sensor,
or simulates short-circuit, power-flow, thermal or transient behavior. Trip demand
is an output requiring a separately engineered simulated protection actuator.
The active signed-native probe does not yet supply this relay with an independent
authenticated sensor stream. Those integrations, numeric review, persistent trip
state, lifecycle transitions and measured fallback deadlines are still required
before AC01 or other integrated protection cases can pass. All 43 cases remain
NOT_RUN, and operating control remains DENY.
