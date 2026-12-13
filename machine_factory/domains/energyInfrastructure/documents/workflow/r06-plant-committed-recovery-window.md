# R06-F05: plant commit before intent ACK

The real owner completes native qualification, commits ACTION_PENDING, reserves
its intent and executes the actual prepared protected adapter. Test-only
instrumentation stops at entry to intent acknowledgement, after the adapter's
COMMITTED audit and durable plant readback but before the ACK method body runs.
The owner exits abruptly with code 89; no ACK, service completion or retirement
occurs. This boundary has one actual plant event, unlike earlier zero-effect
prefixes. No physical actuation or standards-wire qualification is claimed.

The checkpoint joins the original utility/service/intent command and pre-command
state/journal with the committed event, chain head, receipt, observation and
changed state. It requires exactly one reservation, gateway, capability access,
adapter call and plant event, plus zero ACK-body calls. Adapter transaction
readback must prove COMMITTED rather than a speculative candidate or rollback.
The Source activity snapshot is reported as observed; it does not qualify TTL.

The supervisor checks worker termination, cleans only owned auxiliary processes
and explicitly revokes the dead enrollment. A distinct authenticated inspector
uses the frozen package and the existing read-only reconciliation function to
find the exact committed command/event. Same and replacement reservation probes,
utility replay, old regrant and unfinished service-scope reuse refuse. Cold
native invocation denies. Only the separate negative-test Source/enrollment is
cleaned up. Plant history/readback stays unchanged, intent stays PENDING without
an ACK receipt, and the service stays ACTION_PENDING and blocked.

Finding matching completion is inspection evidence, not authorization to retry,
acknowledge or retire the scope. Accountable reconciliation policy, other fault
windows, active-Source TTL/external cleanup, current-main quorum, complete
R06/AC01 acceptance, independent review, certification and admission remain open.

Run `tools/run_r06_plant_committed.py` with the coupled runner's installed
reference-source arguments, `--test-only --run-partial --dynamic-ramp
--electrical-coupling --operating-service` and a fresh private external work
folder. Bounded success deliberately exits 2 and writes
`r06-plant-committed-result.json`. Retain private credentials/logs/state outside
source; publish sanitized joins, source pins and raw-evidence hashes.
