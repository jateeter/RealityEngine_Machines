# R06-F02: inactive provisioned service before utility consumption

This second mapped recovery window uses the real owner and installed reference
workers. It stops at the entry to utility consumption after service provisioning
and worker startup, before the original consumption method body runs. The
checkpoint requires a registered inactive Source, PROVISIONED service, pristine
utility (step 0, evaluation -1, no receipt), no intent and zero plant events.
The owner exits abruptly with code 89 without normal service retirement.

The shared first-window qualifier provides owned process-group supervision,
worker termination verification, explicit dead-enrollment revocation and a
separate certificate-pinned fresh inspection process. F02 uses a distinct
checkpoint kind and refuses F01's consumed-state evidence. Fresh inspection
must leave the utility pristine; it does not call consume, claim replay refusal
for an unconsumed request, resume the owner or dispatch a command. A separately
enrolled negative-test core verifies cold denial and rejection of service reuse;
only its own Source is removed and its enrollment revoked. The original
PROVISIONED service remains blocked pending accountable reconciliation.

Run `tools/run_r06_pre_intake.py` with the nominal coupled operating runner's
installed/reference-source arguments, including `--test-only --run-partial
--dynamic-ramp --electrical-coupling --operating-service`, and a fresh private
external `--work-dir`. The report is `r06-pre-intake-result.json`; successful
bounded STOP/INSPECT evidence deliberately exits 2, not full acceptance PASS.
No installation, global configuration or trust-store changes are needed.

This is isolated reference-path evidence, not current engine-main quorum,
active-Source TTL expiry, external Source retirement, automatic recovery,
complete R06/AC01 acceptance, independent review, certification or admission.
Original review/workplan pins and prior F01 evidence remain historical and
unchanged. Publish sanitized records and source/log hashes; retain private
checkpoints, credentials and databases outside the repository.
