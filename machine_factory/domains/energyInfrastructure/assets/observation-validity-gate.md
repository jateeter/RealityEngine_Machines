# Native observation validity precondition

The [project-local C++ gate](../tools/observation_validity_gate.hpp) enforces a
consumption-time observation precondition around actual native RE/PE cores. It is
implemented for local simulation, not wired into an accepted service or operating
command gateway. Operating control remains DENY and all 43 integrated cases remain
NOT_RUN.

## Implemented behavior

The owner constructs the gate with exact source/sensor identity, input mapping,
writer epoch, configuration revision, machine ID and a bounded lease no longer
than the source TTL. The default lease clock is std::chrono::steady_clock, separate
from native sensor wall-clock freshness and simulation time. A trusted test clock
can be injected for boundary scenarios.

Only successful gate-owned sensor ingress mints a process-local lease. Structurally
invalid frames, mismatched epoch/revision or missing/conflicting source identity
cannot renew it. The native PE receives the complete 32-cell binary vector in one
update. The gate records the accepted frame and source ingress timestamp.

At every consumption attempt it checks source membership, kind, mapping, TTL,
activity, accepted frame/timestamp and absence of overlapping active writers or
duplicate sensor identity. It also checks the monotonic deadline, epoch and
revision. It evaluates the actual currently assembled frame through the native RE
instead of trusting a cached classification, and requires both candidate and merged
classification outputs to be eligible. It checks source validity and the
lease again after evaluation and before invoking the local simulation callback.

A denial invokes no callback. An expired or otherwise invalid lease cannot become
usable merely because the source reappears or feedback emits a new classification.
Fresh trusted ingress is required. Revocation is terminal for that gate; a new
writer/gate starts without a lease. Gate instances cannot be copied or restored.
Configuration changes require revocation and reconstruction, not reuse of old
leases. The owner must also revoke on source recreation: polling snapshots cannot
prove an unobserved remove/recreate cycle that restores identical fields. Fresh data eligibility does not restore incident approval or grant device
authority. Repeated valid simulation reads are permitted; command deduplication
and exactly-once effects are not supplied by this component.

## Trust and integration boundary

The local API assumes a single synchronized owner of both native cores, a trusted
monotonic clock and already authenticated ingress. Matching an epoch string is
not network authentication. The owner must not allow unsynchronized or unauthorized
writes around the gate. Native PE timestamps are not a cryptographic writer
sequence: same-value writes in the same timestamp interval are not independently
attributable by this component. Authenticated writer grants/epochs, anti-replay
sequences, complete configuration/candidate pins, shared-core synchronization,
credential revocation, and secure service-boundary integration remain EI09/EI10
work. No atomicity across separate HTTP requests or a distributed command bus is
claimed. The callback is a local simulation step, not an actuator adapter.

## Native verification

The [fresh-build harness](../tools/probe_observation_candidate_cpp.cpp) checks 25
gate scenarios alongside the 97 unchanged candidate fixtures. It covers cold start,
fresh data, epoch/revision mismatch, exclusive lease deadline while native sensor
TTL remains live, deactivation/removal/recreation, HOLD, duplicate and overlapping
writers, clock regression, restart, malformed/nonfinite/nonbinary ingress, native
frame mutation, mapping drift, expiry during evaluation, terminal revocation and
fresh ingress under a new writer using the default monotonic clock. Exactly two
positive counter-only simulation callbacks are invoked; denied paths invoke zero.

The source-loss controls still reproduce stale feedback without the gate. The
runner pins gate/helper bytes as well as candidate, harness and CPP source bytes,
and rejects changes during compilation/execution. This verifies the isolated
native component, not full EI09 closure, service transport, quorum or admission.
