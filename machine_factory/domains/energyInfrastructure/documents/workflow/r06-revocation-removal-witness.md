# Local revocation and same-owner C++ removal witnesses

2026-12-14. TEST_ONLY supporting evidence for accountable reconciliation, not
reviewer disposition, operational authority, complete recovery or domain admission.
This supplements the [proposed policy](r06-accountable-reconciliation.md).

`read_revocation` opens the existing owner-private authority database read-only,
holds a DELETE-mode read transaction, and verifies expected authority UUID,
original enrollment UUID, exact stored scope/digest/certificate/epoch, current
source pins, writer revision, lifetime and authority-clock consistency. It reads
committed enrollment revocation or certificate blocking explicitly. An expired
lifetime, failed active check or missing store is not a committed revocation.
The assessor never calls authorize_scope, is_active or tick; these can update
clock/expiry state and would not be read-only. No missing store is reseeded.

`NativeRemovalWitness` must be anchored on the actual original, still-live owner
C++ core and grant while its operating Source is registered and inactive. It
retains that core/process/handle, full writer revision and historical Source
identity. Capture reads the same core twice while holding its native lock and
the authority read snapshot. Both readbacks must name the original Source and
show registered=false and source=null, with committed original-scope revocation.
It does not issue a remove operation or call a command. Successful capture is
one-use, serialized across capture threads. Failure permits a later observation
after an accountable actor supplies missing state, never an automatic action.
A new core is not accepted as proof about a dead owner's former core. Closed
handles, changed process/handle, registered/inactive Sources, active enrollment,
foreign scope and caller-built metadata alone refuse a removal witness.

The result joins the original writer scope and hashed Source/authority/enrollment
identities. It remains DENY, with no service retirement, permission restoration
or disposition authorization. It is valid only for the original owner's C++ core
at capture; it is not durable authority to act later. A future disposition API
must recheck fresh evidence and bind the service/intent/plant/reviewer record.
The local clock is explicitly unqualified. Source/authority snapshots do not
establish clock certification, rollback-proof storage or trusted-owner sandboxing.
Python object types/locks guard the intended workflow, not hostile owner code.

## External and historical coverage remain open

Every result explicitly says nativeCoverage=ORIGINAL_OWNER_CPP_CORE_ONLY,
externalSourceCoverage=NOT_ASSESSED and allSourcesRemoved=false. No external
Source inventory or trusted remote removal endpoint has been qualified here.
Reference-worker death, a replacement inspection Source and historical removal
checkpoints do not fill that gap. Existing F01–F10 receipts retain their original
limits; they are not silently promoted to current complete cleanup.

The frozen C++ helper's nativePeCoreSourceRegistered denial flag is known to be
hard-coded. This witness uses actual source_state registered/source readback,
not that metadata flag. Its coordinated native-interface correction remains
separate and the original helper is unchanged.

## Qualification

Run `tools/run_reconciliation_removal_witness.py --test-only --cpp-root` with the
pinned reference C++ checkout and `--work-dir` naming a fresh private task-owned
folder. Use RE_FREE_PORTS=true and caffeinate for local native qualification.
The probe builds the actual library, creates isolated authority/inbox/core state,
and anchors witnesses before explicit test-harness removal/revocation. The
assessor's capture preserves authority bytes. It checks registration, active
scope, closed core, replacement core and witness-reuse refusals. Successful
capture is followed by actual native denial with zero callbacks. The harness's
explicit setup/removal/revocation is distinct from read-only assessment. No plant
command or full AC01 case runs. Bounded success exits 2.

Unit tests use real SQLite authority state; native-object negative fixtures never
qualify as native execution evidence. Native execution belongs to the separate
probe. Raw task-owned state stays private; portable hashes do not authenticate
or make it independently accessible. R06-C04 remains OPEN pending external/source
inventory and trusted connector evidence, later-window utility joins, guarded
accountable disposition/fault tests, complete-case review/run and separate
acceptance, certification and admission.
