# R06-F07: service ACK before explicit Source removal

The real owner executes the protected command, commits the intent ACK and then
commits the actual service ACK. Instrumentation observes the registered Source
immediately after service completion. If still active, it waits up to 1.5 seconds
for inactivity; otherwise it records inactivity at the first observation. Two
actual owner C++ core attempts must deny without increasing callbacks while the durable
owner grant remains active. The Source must stay registered and no retirement
method body may run. The owner then exits abruptly with code 89 before returning
to the normal retirement path.

This remaps the planned expiry/removal window to the actual service-ACK boundary.
Natural expiry can precede its first instrumented observation. Observation and
capture overhead do not establish uninstrumented timing order; native lease and
Source TTL contributions are not isolated. The record therefore distinguishes
both observed orders, narrow inactive-source denial, explicit removal and broad
TTL-only qualification. It never equates inactivity with removal or claims
five-runtime expiry qualification.

The checkpoint joins ACKNOWLEDGED service and intent, the stored receipt/digest,
exact committed event/readback and actual transaction audit. It requires one
service ACK body, zero retirement bodies and a still-registered Source. The
normal gateway's refused replay probe accounts for its second capability access;
there is still exactly one reservation, adapter call and plant event.

A distinct authenticated inspector reopens the frozen records and preserves both
ACKs and the plant. Existing read-only reconciliation must find the exact event.
Same/replacement ACK and reservation writes, utility replay, old writer regrant,
cold invocation and service-scope reuse must refuse. Only the separate negative
test Source/enrollment is cleaned up. The original durable service stays
ACKNOWLEDGED and blocked; inspection never marks RETIRED or restores permission.
Process death ends the old in-process instance without qualifying external
Source cleanup, isolated TTL behavior or automatic reconciliation.

Run `tools/run_r06_service_ack.py` with the coupled runner's installed reference
arguments, `--test-only --run-partial --dynamic-ramp --electrical-coupling
--operating-service` and a fresh private external work directory. Bounded success
intentionally exits 2 and writes `r06-service-ack-result.json`. Retain private
credentials/logs/state outside source and publish sanitized joins, pins and hashes.
R06/AC01 acceptance, current-main quorum, independent review, certification and
admission remain separate and unqualified.
