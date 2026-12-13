# R06-F03: ACTION_PENDING before command reservation

The real owner provisions the service, consumes the utility request, prepares the
adapter and empty intent store, obtains native qualification and commits
ACTION_PENDING through the real service begin method. Test-only instrumentation
then abruptly exits with code 89 before returning to command-gateway
construction or intent reservation. Neither native qualification nor service
state alone establishes plant actuation.

The checkpoint joins the consumed utility receipt, service event and command,
writer scope, active native Source, initial journal/state and existing empty
intent database. It requires zero command-gateway constructions, reservations
and plant events. The supervisor verifies worker termination on owner loss,
cleans only owned auxiliary processes and explicitly revokes the old enrollment.
A distinct authenticated inspection process uses the exact source package,
refuses consumed-utility replay and old writer regrant, and verifies the intent
store is still empty and the service still ACTION_PENDING. A separately enrolled
negative-test core denies cold invocation and refuses service-scope reuse; only
that negative-test Source is removed and its enrollment revoked.

No intent is reserved or command resumed during inspection. The interrupted
service stays blocked pending accountable reconciliation. Process death ends the
old in-process Source instance; this does not qualify active-Source TTL expiry
or external Source removal. No ACK, automatic retirement, complete recovery,
current-main quorum, independent review, certification or admission is issued.

Run `tools/run_r06_action_pending.py` with the coupled operating runner's
installed/reference-source arguments, `--test-only --run-partial --dynamic-ramp
--electrical-coupling --operating-service` and a new private external `--work-dir`.
Bounded success is `PASS_STOP_INSPECT_PENDING_RECONCILIATION`, intentional exit 2,
in `r06-action-pending-result.json`. Keep raw logs, credentials and databases
outside source; publish sanitized joins, source pins and log hashes.
