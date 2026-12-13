# R06-F06: intent ACK before service ACK

The real owner executes the protected adapter and writes the actual intent ACK.
Test-only instrumentation then abruptly exits with code 89 immediately after the
ACK method returns, before returning to service completion. The plant contains
one committed event, the command intent is ACKNOWLEDGED with the exact adapter
response and receipt digest, and the service remains ACTION_PENDING. No service
ACK body has run; no Source retirement or normal cleanup is invented.

The checkpoint reuses the actual command/event/readback/transaction joins of F05
and additionally reads the ACK receipt from SQLite in read-only mode. It requires
one actual intent ACK, zero service ACKs and an exact command/receipt digest join.
The Source activity snapshot is observational, not TTL qualification.

Owned-process supervision and explicit enrollment revocation precede inspection
in a distinct authenticated process against the frozen package. Inspection uses
the existing read-only reconciler, preserves the acknowledged intent/receipt and
plant history, and refuses both same-receipt and replacement ACK writes. Same
and replacement reservations, utility replay, old regrant, cold invocation and
service-scope reuse also refuse. Only the separate negative-test Source and
enrollment are cleaned up. No successful ACK, new command, service completion or
authority restoration occurs in inspection; the service stays blocked.

An intent ACK does not establish service ACK, Source expiry/removal or permission
to act again. Accountable reconciliation, remaining windows, active TTL/external
cleanup, current-main quorum, complete R06/AC01 acceptance, independent review,
certification and admission remain open. Post-commit native cases run separately
from competing builds; all native authority and agreement checks remain intact.

Run `tools/run_r06_intent_ack.py` with the coupled runner's installed reference
arguments, `--test-only --run-partial --dynamic-ramp --electrical-coupling
--operating-service` and a fresh private external work directory. Bounded success
intentionally exits 2 and writes `r06-intent-ack-result.json`. Keep private state,
credentials and logs outside source; publish sanitized joins, pins and hashes.
