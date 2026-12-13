# R06 first recovery window: consumed utility before action

The historical R06-F01 label describes utility consumption before provisioning.
The actual selected path provisions an inactive native Source and persists the
service as PROVISIONED first. It then consumes utility intake, prepares the
candidate, creates an empty intent store, qualifies the Source, begins the action,
reserves the intent, commits the plant, acknowledges intent/service, and retires
its Source. `tools/r06_order_audit.py` records source locations and hashes and
keeps all ten planned windows. Static ordering is not execution qualification.
The original review/workplan and all review pins remain unchanged.

`tools/run_r06_first_window.py` delegates setup/build to the unchanged nominal
runner and invokes its actual owner implementation in a child. Test-only
instrumentation captures the real service and worker identities and exits with
`os._exit(89)` immediately after the actual utility SQLite commit returns, before
adapter preparation or intent creation. No native reply, plant effect or
verification verdict is mocked. All five reference workers exist, but the fault
is before qualification/action; current five-voter quorum and engine-main
behavior are not qualified by this prefix test.

The owner is placed in a task-owned process group. The supervisor first proves
worker termination on connection loss, then terminates any owned auxiliary
projection helper in that group; it does not signal foreign processes. It then
explicitly revokes the dead owner's enrollment. A separate inspection process
reopens the consumed utility, plant and service records. It must refuse utility
replay and old writer regrant and prove zero plant events and no intent. A new
explicit negative-test writer/core is used solely to verify cold native denial
and rejection of another service session while the old scope is unfinished;
that negative-test Source is removed and its enrollment revoked.

The interrupted service remains PROVISIONED and blocked. Inspection does not
invent an ACK, retire an unfinished scope or resubmit a command. Its old native
Source was in-process and inactive; owner-process death terminates that instance.
Active-Source TTL expiry, external/universe Source retirement, automatic service
recovery, the other nine windows, independent review and complete R06/AC01
acceptance remain unqualified. The original runner's deliberate nonpass stop is
retained; the recovery report is separate and exits 2, never release PASS.

Use the same installed/reference-source arguments as the nominal coupled
operating runner, including `--test-only --run-partial --dynamic-ramp
--electrical-coupling --operating-service`, and a new private external
`--work-dir`. No installation or global trust/configuration changes are required.
Private checkpoints, authorities, raw runtime state and child logs remain outside
source control. Publish only the sanitized source-pinned findings and hashes.

Fresh inspection configures a new certificate-pinned projection session with the
same trusted peer/profile scope; there is no plaintext or channel-validation
bypass. The checkpoint records the exact package manifest and commit. Inspection
must use that frozen package. Qualifier upgrades do not justify rebinding stored
history or reseeding a consumed request; the original failed fixture remains
preserved, and corrected end-to-end runs use new isolated state.
