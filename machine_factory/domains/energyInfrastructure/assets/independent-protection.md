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
are false; it does not depend on an AI/model or authorization callback. The base in-memory relay has no reset API. The durable variant below preserves
trips across ordinary restart. Creating a new store is not an approved recovery
procedure; engineering reset/requalification remains open.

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
authenticated sensor stream. Those integrations, numeric review, lifecycle transitions and measured fallback deadlines are still required
before AC01 or other integrated protection cases can pass. All 43 cases remain
NOT_RUN, and operating control remains DENY.

## Durable relay and simulated breaker interlock

The optional DurableProtection relay persists a source/profile contract, exact
private plant binding, evaluation-clock high-water mark, trip reasons and breaker
position in a private SQLite store outside source. Generic startup explicitly
seeds CLOSED without granting operating permission. Any detected trip commits
OPEN before returning a trip result, including when a malformed discretionary
request subsequently raises. OPEN has no reset/reclose API; later nominal input
and ordinary process restart cannot clear it. Missing, corrupt, wrong-binding or
changed-contract stores fail closed without automatic reseeding or migration.

ProtectedStorageAdapter automatically uses this relay's execution interlock.
The lock order is protection, optional authority reservation, then plant writer.
Healthy protection state is reserved through plant commit. A trip commits OPEN
immediately and forces the candidate plant operation to abort. Afterward, every
new protected dispatch reloads OPEN and refuses before controller authorization.
Separate handles encountering a held interlock receive an explicit contention
error; an uncommitted trip request is not acknowledged or queued. There is no
hard-real-time protection guarantee or automatic retry.

Breaker position is stored simulated interlock readback. OPEN blocks this adapter;
it does not change the existing solver's PCC mode, voltage, metering or load
supply and is not an electrical breaker-physics model. Direct offline component
APIs that bypass the protected adapter do not gain the interlock guarantee.
Persistent state is owner-private, not signed anti-rollback storage. Device power
loss, privileged replacement/rollback, priority trip scheduling and authorized
engineering reset/requalification remain unqualified.

Tests include an actual abruptly exiting process after OPEN commit but before
interlock cleanup. Actual durable-plant tests inject a late frequency fault with
controller/comms unavailable, verify unchanged plant state, reopen the relay and
prove nominal input cannot re-enable dispatch. This advances EI06/EI18 preparation;
all 43 integrated cases remain NOT_RUN.

## Authenticated simulator sample provider

The [signed protection source](signed-protection-source.md) now authenticates
detached simulator samples before releasing them to this adapter. Durable replay
checks and exact plant/epoch/profile bindings complement the relay's own limits.
This is tested local producer/consumer composition, not authenticated physical
truth or a qualified network source. The native command runner/peer transport
join and independent metering evidence remain pending.
