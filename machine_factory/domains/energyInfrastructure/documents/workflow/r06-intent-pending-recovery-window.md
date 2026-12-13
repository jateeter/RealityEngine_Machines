# R06-F04: PENDING intent before adapter entry

The real owner consumes the utility request, qualifies its native Source and
commits ACTION_PENDING. A real ScopedSimulationCommand is constructed, its
capability supplied and the actual intent reservation committed. Test-only
instrumentation abruptly exits with code 89 immediately after reserve returns,
before native command evaluation or adapter entry. The checkpoint requires one
gateway construction, one capability access, one reservation, zero adapter calls
and zero plant events. The stored PENDING command and its digest must match the
service, utility, plant and writer scope; no ACK receipt may exist.

Owned-process supervision verifies worker loss and revokes the dead enrollment.
A distinct authenticated inspector reopens the exact frozen package and joins
utility, ACTION_PENDING service, PENDING intent and initial plant records. Both
same-command and replacement reservations must refuse because the slot is
consumed. These are rejected storage probes, not command submissions; no adapter
or gateway is invoked. The record stays PENDING without ACK or reuse. Consumed
utility replay and old writer regrant refuse. A separate negative-test core
verifies cold denial and service-scope blocking; only its Source and enrollment
are cleaned up. The original service stays blocked pending reconciliation.

A PENDING intent generally means uncertain execution, not proof of no effect.
Only this instrumented pre-adapter boundary and checked journal establish zero
plant events here. No automatic retry, ACK synthesis, scope retirement, restored
capability, active-Source TTL qualification, external cleanup, current-main quorum,
full R06/AC01 acceptance, independent review, certification or admission follows.

Run `tools/run_r06_intent_pending.py` with the coupled runner's installed
reference-source arguments, `--test-only --run-partial --dynamic-ramp
--electrical-coupling --operating-service` and a fresh private external work
folder. Bounded success intentionally exits 2 and writes
`r06-intent-pending-result.json`. Preserve private logs/state/credentials outside
source and publish only sanitized joins, pins and hashes.
