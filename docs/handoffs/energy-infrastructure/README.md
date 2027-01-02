[PR #613 non-author review, reproduced findings and corrections](../../../machine_factory/domains/energyInfrastructure/reports/CTS-PR613-non-author-review-corrections.md). Historical evidence is preserved; corrected-head review remains required.

[CTS specialist contract and payload schemas — V0.0.4 revision 1](../../../machine_factory/domains/energyInfrastructure/reports/CTS-specialist-contract-v004.1-payload-schemas.md). Nine local interpretation choices are implemented; external peer agreement and conformance remain pending.

[TN2387 operation/type crosswalk and prepared V0.0.4 baseline](../../../machine_factory/domains/energyInfrastructure/reports/TN2387-operation-crosswalk-and-runtime-baseline.md). Live readiness and source conflicts remain open.

V0.0.4 planning: [TN2387 alignment and CTS conformance roadmap](../../../machine_factory/domains/energyInfrastructure/reports/NIST-TN2387-V004-conformance-roadmap.md). Proposed gates and existing EI anchors; no certification or acceptance granted. V0.0.3 stays closed and CI#1267 remains on hold.

Current G0 evidence join: [EI01–EI24 / AC01–AC43 evidence-to-closure matrix](EVIDENCE_CLOSURE_MATRIX.md) separates recorded issue closure, scoped execution, component support, reviewer decisions and remaining work. [JSON rows](evidence-closure-matrix.json) retain source hashes, ownership/criteria and all selected failures. This is planning, not case acceptance or admission; V0.0.3 remains closed and new work remains V0.0.4.

Current planning review: [26 December completion roadmap](COMPLETION_ROADMAP_2026_12.md) joins the later CI receiver amendment, live EI issue states and remaining native/certification/admission gates. It is additive planning, not a new acceptance or admission decision; the frozen status overlay below retains its historical evidence scope.

# Energy-infrastructure durable handoff

**Current status:** [V0.0.3 reconciliation, complete coverage and V0.0.4 deferrals](CURRENT_STATUS.md) is authoritative for present status; [machine-readable coverage](current-status.json). Later dated supplements and frozen factory records remain evidence, not competing current-status summaries.

This tracked directory is the portable home for task findings and supporting records previously available only under `.ei-task-runs`. Fetch this repository on another machine; no retained worktree path is required to read these documents. Absolute paths inside copied historical receipts identify their original execution environment, not prerequisites on the next machine.

## Historical source and decisions — superseded status snapshot

- [Domain status and twelve open execution/dependency requirements](../../../machine_factory/domains/energyInfrastructure/STATUS.md).
- [Condition dispositions](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-condition-decisions.json): 39 dispositions, one satisfied local regression, 26 ongoing constraints, twelve OPEN work/evidence requirements. This is unsigned author/owner review, not independent acceptance.
- [R08 completion gates](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-r08-rerun-workplan.json) and [R06 recovery qualification](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-r06-recovery-workplan.json).
- [Review assessments and process](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-condition-dispositions.md).
- [Specialist capability delivery](../../../machine_factory/domains/energyInfrastructure/documents/workflow/live-specialist-solutions.md), with authenticated live bindings and certification still unqualified.

## Portable supporting assets

[artifact-index.json](artifact-index.json) maps original local references to tracked evidence paths with exact SHA256 values. It includes the AJV installation/verification receipts, passing meter/electrical logs, merge records, branch-retention inventory, final checks and package result. Where the original review packet duplicates committed source, the index supplies an immutable Git commit/path instead of another source copy. Small packet-only files are retained here. Historical documents are snapshots, not instructions to restore an old pending state.

The [PR490 finding](findings.json) preserves the actual failed check, cause, repair and public workflow links. All ten Machines PRs (#490, #494–#502) merged; the final merge is 26ff6bedd6d7a53b6aa05fec16411836f5c988f5. Combined local checks passed 79 tests and 7,663 package checks; this is not a complete AC01 run or domain admission. The retained worktrees may be detached or removed independently after authorized retention checks; they are not the authoritative document store.

Verify portable assets with `python3 scripts/verify-energy-handoff.py`. The verifier checks tracked evidence digests and reconstructable historical Git blobs without using the original `.ei-task-runs` directories. A non-shallow fetch may be needed to obtain historical Git objects. Matching hashes establish byte consistency, not independent provenance or review approval.

## Cross-repository ownership

RealityEngine_Machines owns domain definitions, decisions, findings and these receipts. [RealityEngine_CI's energy handoff](https://github.com/jateeter/RealityEngine_CI/blob/main/docs/handoffs/energy-infrastructure/README.md) owns integration/transport verification and the workspace-wide persistence directive in [ENGINEERING_CONTRACT.md](https://github.com/jateeter/RealityEngine_CI/blob/main/docs/ENGINEERING_CONTRACT.md). Link sibling-owned records rather than copying mutable conclusions between repositories.

## Historical retained boundaries and next work

The eleven task-owned review worktrees had no unpublished tracked changes or non-ignored untracked files. This audit did not inspect foreign regression worktrees or promote the primary checkout's untracked research_notes/reports. Private runtime material, credentials, grants, databases and proprietary standards are not copied. The raw historical report remains protected local evidence: its derived summary and digest are published, but the raw-report auditors cannot be reproduced from this public handoff alone. Do not substitute a sanitized summary under the original raw report's hash. A protected evidence store with explicit access/retention is needed if that raw evidence must move between machines.

Immediate work remains complete-path boundary/refusal evidence, ten-window recovery qualification, reviewed complete-case runner and fresh execution, then accountable acceptance and separate certification/admission. The persistent records retain no automatic retry, no restored permission, simulation-only scope, provisional standards mappings and the MCP/A2A specialist integration delivery path.

## Published-history reconstruction requirement

Historical reconstruction references use commits reachable from published main, not pre-squash PR heads. The verifier enforces ancestry as well as file digests. Preparation commits retained in the original packet metadata are provenance only, not fetch prerequisites. A full-history clone of main is sufficient; no old local object store or PR-head fetch is needed.

## R01-C02 boundary evidence — 9 December 2026

[The source-pinned packet](r01-c02-boundary-evidence.json) records 50 supporting
boundary/scope/signed-intake checks, nineteen real selected preparation-gate
refusals and five positive native operating-service commands with readback. The
refusals leave plant, relay and utility consumption unchanged and create no
prepared command or capability. The unchanged reviewed runner is delegated to
by a separate opt-in qualifier. The fresh final run deliberately exits 2; it is
not a complete AC01 result. Retained engine reference commits are explicit.

The [initial fixture finding](r01-c02-initial-fixture-finding.json) explains the
accidental coincidence of state age and proposal expiry and its correction. The
[qualification guide](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r01-c02-boundary-evidence.md)
distinguishes screened boundaries, pre-native refusals and actual native effects.
R01-C02 remains OPEN for accountable review of the exact nominal scope or further
complete-path boundary evidence. No case baseline, condition decision, certificate
or admission has been changed. The packet's historical input manifest is verified
from its committed Git blob, not by restoring any private runtime directory.

The owner subsequently accepted the exact R01-C02 nominal scope. See the
[scoped disposition](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-r01-c02-owner-disposition.json).
It retains the evidence hash and authorship/ownership conflict; it is not
independent review or certification. The next engineering focus is R06-C04,
starting with R06-F01. The original boundary packet remains an immutable snapshot
of its pre-disposition state.

## First mapped R06 fault window — 13 December 2026

[Recovery evidence](r06-first-window-evidence.json) binds the observed transaction
order, real owner exit, four workers' termination on connection loss and a fresh
inspection process. The outcome is STOP/INSPECT: consumed utility is preserved,
no command or plant effect exists, old authority/replay refuse, and the service
remains PROVISIONED and blocked. The separate negative-test native Source is
removed; this is not automatic retirement of the interrupted service or an
active-Source TTL qualification. All-window qualification and admission are false.

[Retained failures](r06-first-window-finding.json) identify the missing projection
context and the subsequent deliberate source-drift refusal, with original log
hashes. [The qualifier guide](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-first-recovery-window.md)
states the exact prefix scope, five-reference-worker/current-quorum distinction,
private evidence boundary and no-replay rule.


### R06-F02 pre-consumption crash and fresh inspection

[Portable evidence](r06-pre-intake-evidence.json) records a real abrupt owner
exit at the inactive PROVISIONED boundary before the utility method body runs.
Inspection preserves pristine utility state (step 0, no receipt), zero plant
events and no intent, with old authority and unfinished-scope reuse refused.
The separate inspection test Source is removed; the interrupted service stays
PROVISIONED and blocked. No pending request is submitted or replay-tested in
F02. The same committed qualifier also passes a fresh F01 consumed-state/replay
regression. Raw logs, state and credentials remain in isolated task directories;
the portable record retains their hashes and exact source pins.

Two bounded STOP/INSPECT prefixes do not close R06-C04 or establish automatic
recovery, active-Source expiry, external cleanup, current-main quorum, complete
AC01 acceptance, independent review, certification or admission. Next is F03's
ACTION_PENDING boundary before intent reservation.


### R06-F03 ACTION_PENDING before command reservation

[Portable F03 evidence](r06-action-pending-evidence.json) joins the real committed
ACTION_PENDING service, consumed utility request, active Source and existing
empty intent store. The owner died abruptly before gateway construction or
reservation, with zero plant events. Distinct authenticated inspection preserved
the empty slot and blocked service, refused utility replay and old authority,
and verified cold denial and service-scope reuse refusal. Only the separate
negative-test Source and enrollment were cleaned up. No command resumed or ACK
was invented. The same source commit passed fresh F01 and F02 native regressions.

Raw checkpoints, private state and logs remain in isolated task directories;
this record retains source pins and log hashes. Three bounded prefixes do not
close R06-C04, prove active TTL/external cleanup, qualify current-main quorum or
provide complete AC01 acceptance, independent review, certification or admission.
Next is F04: a reserved PENDING intent before plant commit, with no automatic
retry permitted.


### R06-F04 reserved intent before adapter entry

[Portable F04 evidence](r06-intent-pending-evidence.json) records real durable
PENDING reservation followed by abrupt owner death before adapter entry. The
exact stored command and digest join the service/utility/plant scope; no ACK
receipt or plant event exists. Fresh authenticated inspection preserves that
reservation and rejects same-command and replacement reservation probes without
submitting a command. Utility replay and old authority refuse; the service stays
ACTION_PENDING and blocked. Only the separate negative-test Source/enrollment is
cleaned up. The same input commit passes fresh F01–F03 native regressions.

PENDING alone does not establish no effect or permission to retry. The bounded
pre-adapter checkpoint and journal support that observation for this run only.
The record preserves source pins and private-log hashes; private state remains
outside source. Four bounded prefixes do not close R06-C04 or establish active
TTL/external cleanup, automatic reconciliation, current-main quorum, complete
AC01 acceptance, independent review, certification or admission. Next is F05:
plant committed before intent ACK, with no command re-execution.


### R06-F05 plant committed before intent ACK

[Portable evidence](r06-plant-committed-evidence.json) records a real protected
plant commit followed by abrupt owner death before the intent ACK body runs.
Fresh read-only reconciliation joins the exact command, event, receipt and
readback; it preserves one plant event, a PENDING intent without ACK and the
blocked ACTION_PENDING service. Reservation probes, utility replay and old
permission restoration refuse. No command re-execution or automatic ACK occurs.
Only the separate negative-test Source/enrollment is cleaned up. The same input
commit passes fresh F01–F04 native regressions.

The [prior pre-commit refusal finding](r06-f05-precommit-finding.json) retains the
failed attempt: Source/lease disagreement with the frozen Rust reference caused
rollback and zero durable events. The passing isolated run used new state and
unchanged checks; the earlier command was not retried or reseeded. Both records
retain exact input commits and raw-log hashes, with private state outside source.

Five bounded windows do not close R06-C04, establish active TTL/external cleanup,
authorize reconciliation/ACK, qualify current-main quorum or provide full AC01
acceptance, independent review, certification or admission. Next is F06: intent
ACK persisted before service ACK.


### R06-F06 intent ACK before service ACK

[Portable evidence](r06-intent-ack-evidence.json) records an actual durable intent
ACK followed by abrupt owner death before service completion. The stored receipt
and digest join the exact committed command/event/readback. Fresh authenticated
inspection preserves ACKNOWLEDGED intent, one plant event and an ACTION_PENDING
blocked service. Same and replacement ACK writes, reservations, replay and old
permission restoration refuse. No command or service ACK is resumed. Only the
separate negative-test Source/enrollment is cleaned up.

F06 and adjacent F05 native cases ran separately and passed against the same
source commit. F01–F04 native prefixes were not rerun here; their pinned evidence
is retained. Raw credentials/state/logs remain outside source, with exact pins
and hashes recorded. The Source was inactive at the F06 checkpoint; this does
not qualify dedicated TTL expiry or removal. F07 must distinguish expiry already
observed from explicit removal after service ACK.

Six bounded windows do not close R06-C04 or authorize reconciliation, retirement,
current-main quorum, full AC01 acceptance, independent review, certification or
admission. Next is F07's service-ACK/removal boundary and expiry-order review.


### R06-F07 service ACK before Source removal

[Portable evidence](r06-service-ack-evidence.json) joins the actual service ACK,
intent receipt and exact committed plant event/readback before retirement.
The owner C++ Source was already inactive at the first post-ACK observation but
still registered, with the durable grant active. Two actual denied attempts
preserved callback count four. This is observed inactivity/denial, not explicit
removal, isolated TTL causation or five-runtime expiry qualification.

Fresh authenticated inspection preserved both ACKs and the single plant event,
refused rewrites/replay/regrant and kept the unfinished service blocked rather
than RETIRED. Only its separate negative-test Source/enrollment was cleaned up.
F07 and adjacent F06 ran alone and passed against the same input commit. F01–F05
native prefixes were not rerun; their pinned evidence remains unchanged.
Private state/logs/credentials stay outside source, with exact hashes retained.

Seven bounded windows do not close R06-C04 or establish automatic reconciliation,
external cleanup, current-main quorum, full AC01 acceptance, independent review,
certification or admission. Next is F08: actual Source removal before RETIRED.


### R06-F08 Source removed before durable RETIRED

[Portable evidence](r06-source-removed-evidence.json) records actual owner C++ PE
Source removal before abrupt death and before the RETIRED transition body ran.
Registered=false/source=null readback and two denied attempts without callback
growth distinguish removal from inactivity or process death. Fresh authenticated
inspection preserves both ACKs, exact receipt/readback and one committed event,
and keeps the ACKNOWLEDGED service blocked rather than retiring it. No command,
permission or new service scope is restored. Only the separate negative-test
Source/enrollment is cleaned up.

F08 and adjacent F07 ran alone and passed against the same input commit. F01–F06
native prefixes were not rerun; earlier pinned evidence is retained. Raw private
state/logs/credentials remain outside source, with exact hashes recorded.
The [registration metadata finding](r06-source-removal-metadata-finding.json)
documents the frozen helper's hard-coded reply flag; actual Source presence is
checked through source_state. A coordinated native-interface review remains
necessary before fixing that metadata contract.

Eight bounded windows do not close R06-C04, authorize automatic reconciliation
or establish worker/universe cleanup, current-main quorum, full AC01 acceptance,
independent review, certification or admission. Next is F09's expiry/revocation
faults around begin/commit.


### R06-F09 four authority fault boundaries

[Portable evidence](r06-authority-faults-evidence.json) records expiry/revocation
before begin, coupled expiry after speculative UPDATE before commit, and
revocation before the authority fence. Actual refusals and fresh inspection
preserve consumed utility, zero plant events and blocked service scopes, with
empty or PENDING intent as appropriate. Speculative UPDATE rolls back; pre-fence
revocation prevents plant-transaction entry. Native C++ denial, replay/regrant
refusal and one-shot gateway refusal are explicit. No command, ACK, retirement
or permission is restored. Adjacent F08 also passed on the same input.

The batch reused one fully inventoried build while keeping state, PKI and worker
processes fresh. Existing dependencies were linked, not installed, and their
bytes verified unchanged. Raw build/dependency inventories and credentials/state
remain private; source pins and hashes persist here. F01–F07 native prefixes were
not rerun; prior pinned evidence is retained.

Earlier rejected [dependency](r06-f09-preparation-finding.json),
[inspection](r06-f09-inspection-finding.json) and
[expiry-boundary](r06-f09-expiry-boundary-finding.json) runs remain documented.
The final case expressly couples Source inactivity and actual command deadline
expiry; no TTL-only/lease-only or five-voter expiry claim is made. The real fence
serializes authority writes, so revocation is injected before acquisition; a
SQLite test verifies contention is never acknowledged as successful revocation.
R06-C04, F10, accountable reconciliation, external cleanup, full acceptance,
independent review, certification and admission remain open.


### R06-F10 fresh enrollment against unfinished scopes

[Portable evidence](r06-restart-scope-evidence.json) covers actual owner death
with PENDING intent/registered Source and with ACKNOWLEDGED intent/service after
actual Source removal. Two distinct authenticated inspectors obtained fresh
identity joins while retaining code/certificate pins. The actual command
constructor rejected old-intent/new-writer binding before token creation; cold
native attempts denied without callbacks. Old scopes stayed blocked and durable
records remained unchanged. No command, permission, lease, ACK or retirement was
restored. Only separate negative-test Sources/enrollments were cleaned up.

Both cases passed bounded STOP/INSPECT in 380.41 seconds (exit 2), with one
verified build and fresh state/PKI/processes. Sixty-three recovery tests and three
R06 review regressions pass; 1,403 existing dependency files verified unchanged
with no installation. Prior native windows were not rerun. Private raw evidence
is retained separately; its hashes do not make it portable or independently
verified. Source pins and sanitized joins persist in this repository.

All ten mapped windows having bounded evidence does not close R06-C04. Native
witnesses are fresh-owner C++ core only; old capabilities are not persisted or
replay-tested and trusted-owner bypass is not sandboxed. Accountable reconciliation,
external cleanup, remaining scope/reviews and a reviewed complete AC01 run remain
open, followed by separate acceptance, certification and admission. Next is an
accountable reconciliation/retirement policy without committed-command replay.


### Read-only interrupted-service assessment and proposed reconciliation policy

The [policy and remaining work sequence](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-accountable-reconciliation.md)
define accountable review and safe retirement prerequisites. The
[assessment receipt](r06-reconciliation-assessment-evidence.json) records 12 real
SQLite/simulator tests and read-only assessment of the two retained F10 stores.
Their results are PENDING_NO_MATCHING_COMPLETION and
ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED. All database bytes remain unchanged;
neither result approves retirement, supplies missing ACKs or restores permission.
The synthetic test service events are not native Source observations. These are
retained-state assessments, not new native runs or full AC01 acceptance.

Reproduction uses `tools/test_operating_reconciliation.py` for synthetic fixtures.
For retained private stores, export the complete factory package from the
receipt's simulatorInputCommit and import its existing durable/service helpers
before loading `tools/operating_reconciliation.py` from assessmentInputCommit.
Call `assess(service_directory, intent_directory, plant_directory,
original_writer_revision, original_run_id)` with the original private paths.
Preserve the plant binding: do not relocate/reseed the stores, alter source pins
or overwrite evidence. Read original coordinates from the retained private
request/checkpoint; do not publish those credentials. Compare every database
byte before/after. Exact package reconstruction is required: attempting the old
F10 journal from current factory sources refused at the source-pin guard, and
that refusal was retained rather than bypassed. Original private stores are not
available through this Git repository; the portable receipt cannot independently
reproduce or authenticate them without owner-controlled access.

The inherited tracked Node dependency link points back to itself. Initial tests
could not load Ajv. Existing CI MCP dependencies enabled development checks but
had fast-uri 3.1.2 instead of locked 3.1.3. With explicit owner approval, the final
assessment tests and retained-state reads used a separate task-owned repository-
lock installation with lifecycle scripts disabled. No shared checkout, global
configuration or trust store changed. The link finding remains unfixed here.

R06-C04 remains OPEN. Authority revocation, current native/external Source removal,
pre-intent/utility joins, accountable disposition, its guarded retirement API and
fault qualification remain next, before a reviewed complete-case run and separate
acceptance/certification/admission. The policy is a proposal, not reviewer approval.


### First-window pre-intent and signed utility joins

[Portable evidence](r06-preintent-utility-evidence.json) and the
[assessment contract](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-preintent-utility-assessment.md)
cover PROVISIONED/event-free-plant F01/F02 snapshots. The assessor rechecks the
pinned utility signature, full journal/state/scenario/candidate/command joins,
exact consumption receipt and replay clock. It distinguishes consumed and
unconsumed utility requests without consuming either. Intent-path absence is
observed twice, never treated as historical proof, an empty slot or retry permission.
Current utility freshness, old authority and current Source removal remain unassessed.

Fifteen new real signature/SQLite/simulator tests pass, along with 12 assessment,
7 utility-intake, 63 recovery and 3 R06 review regressions. Retained F01/F02 reads
use their complete original simulator packages and original private coordinates;
all database bytes remain unchanged. These are not fresh native runs. Existing
approved isolated lock-pinned dependency files verified unchanged; no further
installation was performed. An initial test overlapped a package reseal and
refused changed source pins; that failed log is retained and final qualification
was rerun after sealing, without guard changes.

Reproduce synthetic checks with `test_preintent_reconciliation.py`. For retained
snapshots, export each original factory package at simulatorInputCommit, place
its tools directory before the new assessor's tools directory in PYTHONPATH,
and call `assess_preintent` with original coordinates, scope, run, utility pin,
certificate and signed envelope from the private request/checkpoint. Preserve
plant-path bindings and original source pins. Neither raw credentials/state nor
local coordinates are published here; sanitized hashes do not provide independent
access or authenticate trusted-owner data. Read locks do not prove filesystem
absence history or freeze native/remote authority state.

R06-C04 remains OPEN. Next is trusted old-enrollment revocation and current
native/external Source-removal evidence; later-window utility joins, accountable
disposition and its fault qualification, then the reviewed complete AC01 run and
separate acceptance/certification/admission remain required.


### Local committed-revocation and same-live-owner removal witnesses

[Portable native evidence](r06-revocation-removal-evidence.json) and the
[witness contract](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-revocation-removal-witness.md)
record a fresh C++ library build and two successful same-core removal/revocation
captures in 39.56 seconds, intentional exit 2. Actual original-source readbacks
show registered=false/source=null while a read-only original-authority snapshot
contains committed revocation. Capture preserves authority database bytes. The
probe separately performs explicit test-harness removal and revocation; no
recovery/retirement endpoint is introduced. Native attempts afterward deny with
zero callbacks. Registered Source, active authority, replacement core, closed
original core and witness reuse are actually refused.

Twelve new authority tests, 14 authority regressions, 12 assessment regressions,
15 pre-intent regressions, 63 recovery tests and three R06 review regressions pass.
Existing approved isolated dependency bytes verified unchanged; no new install.
The [initial startup finding](r06-removal-startup-finding.json) retains a
projection-fixture failure before native build. The helper discards worker stderr,
so its cause is unconfirmed. That state was not reused; the successful fresh
attempt used the same source input after dependencies were linked/import-checked.

Reproduce with `run_reconciliation_removal_witness.py --test-only`, the receipt's
pinned reference C++ checkout and a fresh private work directory, with
RE_FREE_PORTS=true and caffeinate. Raw owner-private state/logs and ephemeral
fixture material are not published here; sanitized hashes do not authenticate
trusted-owner data or make raw evidence independently accessible. The known
hard-coded registration denial flag remains separate from actual source_state
readback. No historical checkpoint or recreated dead-owner core is promoted.

Every witness keeps externalSourceCoverage=NOT_ASSESSED/allSourcesRemoved=false,
DENY and no disposition authorization. **R06-C04 remains OPEN.** Next is the
required Source inventory and trusted connector evidence for external cleanup,
then service/intent/plant/reviewer joins, guarded accountable disposition/fault
qualification, complete-case review/run and separate certification/admission.


### Required Source inventory and scoped cleanup assertions

The [inventory/evidence contract](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-cleanup-source-inventory.md)
and [qualification receipt](r06-cleanup-inventory-evidence.json) freeze the five
native instances in the pinned reference-owner setup. Four worker Sources reuse
energy.source inside different runtime namespaces; original runtime/session
identity and writer scope are mandatory. The profile links each Source to its
actual creation code. Caller-shrunk inventories and substituted instances refuse.
Original-owner runtime binding capture is not implemented here; the receipt's
binding values are explicitly synthetic fixtures, not a discovered live inventory.

Signed assertions require operator-approved endpoint/member/key bindings, exact
Source/runtime/scope and inventory/challenge hashes, fresh bounded observations
and absence/subscription-closure assertions. They reuse the existing signature
verifier and freeze caller JSON before signature I/O. The shipped connector
allowlist is empty. Seventeen actual cryptographic tests and 99 regressions pass;
even five valid fixture signatures retain incomplete inventory, unqualified live
connectors, blocked service and no disposition authorization. No new installation,
native run, external readback, removal or permission change is claimed.

Reproduce with `test_cleanup_source_inventory.py` using existing OpenSSL. Unit keys
and receipt assertions are synthetic; the existing organizational-certifier key
is not used or enrolled as a connector. The receipt binds exact source/profile/
policy revisions and creation-code hashes. No raw production endpoint, session
credential or approved connector has been invented. Existing same-owner native
witnesses retain their separate qualifications and cannot be replaced by a generic
signed assertion. Challenge validation does not constitute durable one-use action
authorization or proof of later freshness.

**R06-C04 remains OPEN.** Next is original-owner creation/session inventory capture
and accountable external-scope review, followed by actual trusted connector bindings
and readback qualification. Discover scope-specific BACnet/MQTT and other producers
without stopping shared providers, deleting retained evidence or treating physical
assets as cleanup targets. Then join service/intent/plant/reviewer evidence, add
guarded disposition/fault tests and complete the reviewed fresh AC01 run before
separate acceptance, independent review, certification and admission.


### Accountable reconciliation API: pinned nominal ten-window qualification

The [API contract](../../../machine_factory/domains/energyInfrastructure/documents/workflow/r06-nominal-reconciliation-api.md)
and [source-pinned qualification evidence](r06-nominal-reconciliation-evidence.json)
now implement the original **R06-C04** reconciliation requirement for the exact
PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION profile. This supersedes earlier entries'
next-step recommendations for that profile: broader external connector discovery
is not an additional blocker for this explicitly local, isolated simulation.
The ten original fault windows were exercised through **14 fresh native origins**
in 1654.48 seconds, intentional bounded exit 2.
Nine retained zero plant commits, one retained its committed result with missing ACK,
and four preserved their existing ACK. Every original service retired exactly once;
all plant, intent, utility and authority database bytes remained unchanged.
No committed command was replayed and no ACK was fabricated.

The live original owner captured all five isolated native process identities,
host/boot and creation-code context before fault injection. The API requires their
termination plus original committed revocation, exact durable joins and an explicit
signed proposal approval. This proves ended in-memory instance lifetimes for these
pinned implementations; it does not claim an explicit remove-source RPC or removal
of persistent external BACnet/MQTT Sources. Retirement and its approval/audit receipt
commit together in one FULL-synchronous service-database transaction. Read evidence
locks span commit. Inspect and duplicate approved calls recover the same receipt;
no old grant, intent or schedule is automatically resumed.

Eighteen API tests pass, including six abrupt-exit phases, stale/unsigned/tampered/
expired approvals, live/unrevoked owners, concurrent callers and evidence contention.
Another 116 existing regressions pass (134 total). Package integrity passes 8,003
checks for 1,148 assets. Native and unit runtime bytes are pinned to
`78b402b6f565aa30536128b2a0b6298977672190`; reference workers use the historical
commits in the evidence, not an asserted current-main five-voter release gate.
Existing approved simulator dependencies were reused; no installation occurred.
The [development findings](r06-nominal-api-development-findings.json) retain the
initial F09 checkpoint-schema refusal after eight successful origins and the test
harness correction. The refused state was not reset or promoted into a pass.

**R06-C04 technical recommendation: satisfied for this exact pinned nominal
fault workplan, subject to accountable author/owner review.** Qualification uses
explicit TEST_ONLY reviewer signatures. It does not record a John Teeter decision,
independent review or a production reviewer key binding; the shipped reviewer
allowlist is empty. Owner-private stores/local clocks are not rollback-proof or
independently certified. Later-step/general/deployed recovery is outside this
profile. **R06-C05** (remaining reviews and fresh complete AC01 execution), independent
certification and corpus admission remain separate; this batch ran zero complete
acceptance cases and grants no new operating authority.

Reproduce with `tools/run_nominal_reconciliation.py --test-only`, the source-pinned
reference build inputs and fresh protected state, using RE_FREE_PORTS=true and
caffeinate. Use the API tests via unittest discovery. The portable handoff verifier
checks published fixture signatures, exact source/manifest hashes, all 14 outcomes
and immutable receipt joins without depending on the retained original worktree.
All 348 portable checks pass; six negative mutations (retirement, authority, scope,
missing origin, signature and outcome) are refused.
Private state, keys and raw logs remain protected; their published hashes alone do
not make raw evidence independently accessible or certify its author.


John Teeter subsequently responded **“Accept R06-C04 for the pinned nominal
scope.”** The [additive scoped disposition](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-r06-c04-owner-disposition.json)
binds that exact response, author/owner conflict and qualification hashes.
**R06-C04 is satisfied within the accepted nominal scope.** The evidence packet
remains the immutable pre-disposition execution snapshot; its false owner-decision
flag describes the fixture batch, not this later decision. No original condition
decision, review/workplan or execution manifest is rewritten. R06-C05 is next;
full AC01 acceptance and independent certification/admission remain separate.

Post-disposition metadata resealing passes 8,009 offline integrity checks for
1,149 assets. The portable verifier now passes 349 checks, including the exact
owner-response/evidence join. The executed 1,148-asset manifest remains pinned in
the immutable qualification packet; no native execution of changed metadata is
claimed or required to establish the unchanged tested runtime bytes.


## 15 December 2026 — BACnet/MQTT cleanup followup

The owner selected the broader cleanup integration after accepting nominal
R06-C04. [CI PR #1064](https://github.com/jateeter/RealityEngine_CI/pull/1064)
contains the owned-provider implementation, 44 passing local tests with zero
skips and 46 passing isolated native BACnet/SC/C++ checks. Three real provider
shutdowns each verified absence of five enrolled Sources and preservation of
baseline Sources. See CI's [workflow](https://github.com/jateeter/RealityEngine_CI/blob/37c072ec93a32ff45e0e77279c2f78156812e0ef/docs/ENERGY_SCOPED_PRODUCER_CLEANUP.md)
and [portable evidence](https://github.com/jateeter/RealityEngine_CI/blob/37c072ec93a32ff45e0e77279c2f78156812e0ef/docs/handoffs/energy-infrastructure/scoped-producer-cleanup-evidence.json).

The MQTT owner API has component tests; live authenticated connector/wire
qualification remains pending. Shared MQTT bridges and restarted-owner adoption
refuse. Scope-specific cleanup grants no new control or service-retirement
authority and deletes no evidence. R06-C04's accepted local nominal scope stands;
R06-C05/full AC01, independent certification and corpus admission remain separate.


## 15 December 2026 — R06-C05 current readiness and complete-case plan

The [ordered workplan](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r06-c05-completion-workplan.md)
and [machine-readable inventory](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-r06-c05-readiness-plan.json)
record current R07/R08 decisions, all twelve original execution/dependency rows,
ten criterion joins and seven completion steps. Old review snapshots are retained;
later owner dispositions and native/advisory evidence are joined additively.
The accepted nominal C04 closure and six R07/R08 ongoing requirements stand.
No complete runner exists; its partial predecessor still returns 2, and AC01
remains NOT_RUN. Thirty-one review tests and the zero-execution refusal preflight
pass. C05-P01 (read-only review/admission overlay) is the immediate implementation.
Current five-voter comparisons, not old follower-role labels, govern new quorum
claims. MQTT/LoRa/wrapper work is deferred under Machines #547 / CI #1066; a live
MQTT endpoint is not an immediate requirement. No certification/admission follows.

## 15 December 2026 — current overlay and complete runner implemented

This supplement supersedes the earlier “no complete runner exists” implementation
status; the frozen planning JSON remains historical. C05-P01 now provides a
read-only, hash-bound current overlay and ten-criterion matrix. C05-P04 provides a
separate complete nominal runner, preserving the partial lane and case baseline.
The [workflow](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-complete-runner.md)
explains exact execution-review signing, empty default reviewer policy, source
pinning, five-voter native comparison, read-only validation and failure behavior.

[Portable rehearsal evidence](ac01-complete-runner-rehearsal-evidence.json) pins
input commit `9e05536450a3dd68a222a1bf65fc72c998a94ba5` and its 1,164-asset manifest.
The fresh rehearsal completed in 504.489 seconds: five distinct command owners,
125 native member calls, five durable ACK/readbacks, five actual Source
retirements, 1,435 independent electrical checks and 886 ramp checks. The separate
protection oracle confirms finite service loss and UNKNOWN island frequency.
Fixture PRE03 remains explicitly unapproved; `completeCaseExecuted`, case
acceptance, certification and domain admission remain false. The expected exit is 2.

Run `python3 scripts/verify-ac01-complete-runner.py` from the repository root for
1,349 source/signature/recorded-observation integrity checks, or
`python3 scripts/verify-energy-handoff.py` for the combined portable packet.
The verifier reconstructs executed package bytes from Git history; it does not
need private paths or recreate the native run. Only the fixture public key and
signed fixture envelope are published. Private keys, trust policy, raw stores
and original failure logs remain in the retained task run directories. The
portable extract records their hashes and the distinction between ACK readback
and the enclosed plant receipt.

After completion, a read-only actual-store inspection repeated both numerical
oracles and refused five altered utility/voter/service cases, making zero
adapter calls. The top-level revalidation gate separately refused a missing
Node path and then a changed CI source/Java-launcher contract. These refusals
were preserved; review bindings were not relaxed to reuse stale authorization.
The first two development attempts failed before command dispatch; a third
successful rehearsal exposed ambiguous fixture criterion wording, corrected
before the final run. Their original logs and stores are retained.

Next: C05-P02 applicability and parent-review packets, followed by accountable
review of exact runtime inputs. A genuine reviewed fresh complete execution,
case acceptance, independent certification and corpus admission remain open.
This run does not qualify current deployed engine routes, live specialist
correctness, physical equipment, standard wire interoperability or MQTT TLS.

## 15 December 2026 — C05-P02 current parent-review packets

The [current review guide](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-current-parent-reviews.md)
and [machine-readable index](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-current-parent-review-packet.json)
now bind seven PENDING parent requests, all 34 R02–R08 condition rows and an
11-row current integration applicability supplement. Historical R07/R08 profiles
are retained. The supplement acknowledges BACnet/FSGIM-surrogate and historical
live A2A evidence without treating either as nominal-runner wire qualification,
independent numerical truth or operating authority. Accepted child decisions and
scoped C04 satisfaction are carried forward without duplicate questions.

Packet preparation/verification performs no runtime activity and issues no
approval. Start reviewer disposition with the [R02 brief](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-current-parent-reviews/r02.md).
Parent responses require exact packet/source hashes, rationale, relevant competence
and conflicts; record them separately from the generated requests. A new reviewed
runtime execution contract is still required before genuine execution. The case
baseline, reviewer allowlist, independent certification and admission remain unchanged.

## 15 December 2026 — R02 limited-purpose owner response recorded

The [R02 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r02-parent-owner-disposition.md)
memorializes the explicit selection “Accept exact nominal scope with continuing
conditions” and the verbatim rationale “approved for purposes of proof of entire
workflow of domain acceptance”. The exact PR #552 request and source index are
pinned. R02-C01–C03 continue and C04 stays OPEN. No experience/credential statement
was supplied; none is inferred, and author/owner conflicts remain explicit.

The [current owner-review status](../../../machine_factory/domains/energyInfrastructure/acceptance/ac01-current-owner-review-status.json)
distinguishes this accepted workflow-proof scope from unchanged historical parent
records. R03–R08 remain pending for workflow proof. Neither this disposition nor
its verifier grants runtime authority, signs/enrolls trust, closes the case or
issues certification/admission. The next accountable parent review is R03.

## 15 December 2026 — R03 workflow-proof response recorded

The [R03 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r03-parent-owner-disposition.md)
memorializes “Accept nominal workflow-proof scope with continuing conditions”
against the exact PR #552 request. C01–C03 continue, C05 retains local-regression
satisfaction and C04 remains OPEN for fresh complete-path evidence. The earlier
R02 purpose is attributed through its original receipt hash, not represented as
new R03 testimony. No additional rationale, credentials or independence is inferred.

The current owner-review status now has two nominal workflow-proof acceptances
(R02/R03) and five pending (R04–R08). Runtime authority, case acceptance,
certification and admission remain ungranted. Historical requests/decisions,
the case baseline and default trust policy are preserved. R04 is next.

## 15 December 2026 — R04 workflow-proof response recorded

The [R04 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r04-parent-owner-disposition.md)
records “Accept nominal workflow-proof scope with continuing conditions” against
the exact PR #552 metering/accounting packet. C01–C04 continue; C05 stays OPEN.
Facility-side directional PCC counters retain 0.01 Wh floor quantization, residue,
same-epoch differences and discontinuity/overflow refusal; feeder/capacitor/storage
accounting remains separate. Physical uncertainty is unqualified and electricity
carbon intensity is uncomputed. Prior R02 purpose is attributed as context without
inventing new rationale or credentials.

The current owner view records three workflow-proof acceptances (R02–R04) and
four pending (R05–R08). Historical records, earlier receipts, baseline and trust
policy remain unchanged. No runtime authority, case acceptance, certification or
admission follows. R05 is next.

## 15 December 2026 — R05 workflow-proof response recorded

The [R05 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r05-parent-owner-disposition.md)
records “Accept nominal workflow-proof scope with continuing conditions” against
the exact PR #552 protection/contact packet and original analytical assessment.
C01–C04 continue; C05 stays OPEN. Assumed contact independence, modeled 5 ms/100 ms
openings, the 725 ms finite-support cutoff, total/critical unserved energy,
1 ms/up-to-3 J approximation and UNKNOWN frequency are retained. No physical
protection, independence, continuity, stable-island or grid-forming claim follows.

The current owner view records four workflow-proof acceptances (R02–R05) and
three pending (R06–R08). Prior R02 purpose is attributed without inventing new
rationale/credentials. Earlier receipts and historical records, baseline and trust
policy remain unchanged. Runtime authority, case acceptance, certification and
admission remain separate. R06 is next.

## 16 December 2026 — R06 workflow-proof response recorded

The [R06 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r06-parent-owner-disposition.md)
records “Accept nominal workflow-proof scope with continuing conditions” against
PR #552's exact lifecycle/recovery packet. C01–C03 continue; C04 keeps its accepted
first-window local-recovery satisfaction without reopening or widening; C05 stays
OPEN for R07/R08 and fresh complete-case evidence. Utility freshness, Source TTL,
native lease and simulation clocks stay separate. Exact ACK/readback/retirement
joins and no retry/replay/regrant remain required; later-step/deployed recovery
remains unqualified.

The current owner view records five workflow-proof acceptances (R02–R06) and two
pending (R07/R08). Prior R02 purpose is attributed without inventing new rationale
or credentials. Earlier receipts, requests, historical records, baseline and trust
policy remain unchanged. Runtime authority, case acceptance, certification and
admission remain separate. R07 is next.

## 16 December 2026 — R07 workflow-proof response recorded

The [R07 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r07-parent-owner-disposition.md)
records the direct-chat response to the requested question repost: “Accept nominal
workflow-proof scope with continuing conditions”. The exact PR #552 request/index
and eleven-row applicability supplement are bound. C01–C04 continue; C05 stays OPEN.
MCP/A2A remains the delivery path, SOAP/WSDL/XML is peer-conditional, and BACnet/FSGIM
and other mappings retain their limits. No OASIS wire conformance, normative
equivalence, current endpoint health or live specialist certification is inferred.

The current view records six workflow-proof acceptances (R02–R07), with R08 pending.
Prior R02 purpose is attributed without inventing new rationale or credentials.
Earlier receipts, frozen requests/proposals, historical records, baseline and trust
policy remain unchanged. Runtime authority, case acceptance, certification and
admission remain separate. R08 is next.

## 16 December 2026 — R08 workflow-proof response recorded; parent requests complete

The [R08 disposition](../../../machine_factory/domains/energyInfrastructure/documents/workflow/ac01-r08-parent-owner-disposition.md)
records “Accept nominal workflow-proof scope with continuing conditions”. It binds
the exact request, complete-runner sources, fixture evidence and the preceding six
owner decisions through an embedded, source-checked snapshot and published Git
ancestry. C01–C02 continue; C03–C05 remain OPEN for genuine reviewed execution,
condition joins and accountable acceptance. Fixture PRE03 remains unapproved.

All seven R02–R08 parent workflow-proof responses are now recorded. This does not
authorize a run or accept/admit the domain. Prior receipts, requests, historical
engineering/condition records, baseline and trust policy remain unchanged. No new
rationale, credentials, independence, certificate or signing enrollment is inferred.
Next is preparation/review of a new exact execution contract and runtime inputs
(C05-P03/P05); fresh execution and actual acceptance remain separate gates.

## 16 December 2026 — fresh exact execution-contract candidate prepared

Following R08, the existing runner's preparation-only mode exported a fresh
[review packet](ac01-current-execution-review-contract.json), explained in the
[preparation brief](ac01-execution-review-preparation.md). It binds the final sealed
1,200-asset factory package, all ten criteria, actual native/tool/dependency inputs,
owner context and a unique private work scope. Expected exit 2 confirms
REVIEW_CONTRACT_PREPARED_NOT_AUTHORIZED: no runtime state, worker, PKI, dispatch,
reviewer enrollment or signature was created. Private paths/keys are excluded.

The public packet and offline verifier support review on another checkout, not
execution on a different host/scope. All seven parent workflow-proof responses
are present; fresh explicit execution review/signature and trust binding remain
required. The factory bytes remain unchanged after preparation; these review
artifacts are outside that package. No case acceptance, certificate or admission
is issued. C05-P03/P05 operator review is the next gate.

## 16 December 2026 — signing handoff and input refresh

The [operator signing handoff](ac01-execution-signing-handoff.md) now includes a
verified local public-key binding and the owner-reiterated workflow-proof purpose.
The unsigned execution decision and disabled policy cannot dispatch. Revalidation
found a changed CI integration-source digest, so the current contract uses a fresh
UUID/work scope and preserves the old candidate as superseded. The default trust
policy and sealed factory package are unchanged. Explicit reviewer competence/limits
and a signed exact execution decision remain required. No private key was accessed.

## 16 December 2026 — owner-approved nominal execution-key rotation

The owner reported a forgotten key passphrase, generated a new encrypted P-384 key,
and approved rotation after verifying a possession challenge. The [rotation record](ac01-nominal-key-rotation-20261216.json)
preserves the old/new fingerprints, owner direction and public proof. Verification
was independently repeated without accessing the private key. Only the disabled
nominal execution-policy template selects the new key. Historical key/records and
organizational-certification authority remain unchanged. A fresh contract binds
the sealed 1,201-asset package and a new UUID/work scope. The owner must still sign
locally before a genuine run. No acceptance, certification or admission is issued.

## 16 December 2026 — genuine reviewed nominal run completed

The fresh run under the owner-signed, rotated-key execution decision returned
`EXECUTED_COMPLETE_SIMULATION_PASS` (exit 0) in 552.965 seconds. All ten criteria,
including genuine PRE03 review, passed. Five pinned native voters performed
125 member calls across five distinct command-owner scopes, durable ACK/readback
joins and retired Source scopes. Independent validation passed 1,435 electrical
and 886 ramp checks. A later read-only inspection confirmed the original stores
and refused five adverse mutations with zero adapter calls. No command was retried.

The [run brief](ac01-reviewed-nominal-run.md), [portable evidence](ac01-reviewed-nominal-run-evidence.json)
and [pending acceptance request](ac01-reviewed-nominal-run-acceptance-request.json)
retain exact source/contract/review hashes. Raw stores, grants and PKI remain
private. The source commit is `949adc026de21e6035590e0ea1b4d1ca36c3752d`;
the factory package and NOT_RUN acceptance baseline remain unchanged. Runtime
execution is now observed; case acceptance is not yet recorded. Independent
engineering review, deployed-release qualification, certification and admission
remain separate. The exported historical signature grants no current authority.

## 16 December 2026 — nominal run accepted; scoped baseline recorded

The owner explicitly accepted the observed run solely as nominal workflow proof,
retaining continuing conditions. The [acceptance and baseline brief](ac01-nominal-acceptance-and-baseline.md)
links the additive owner receipt and proposed 43-case scoped baseline projection.
AC01 alone has an accepted nominal workflow-proof result; no general acceptance
passes are added and the other 42 rows are unchanged. The original proposal is
retained; a separate [scoped baseline](ac01-nominal-workflow-proof-baseline.json)
is now recorded under the owner’s direction to continue.
Historical requests, signed execution/run reports, original case baseline, sealed
factory package and trust policies remain unchanged. Certification and admission
are separate. The nominal execution → owner disposition → scoped baseline chain
is complete; broader release/admission follows its own process.

## 18 December 2026 — TEST_ONLY domain-admission control flow rehearsed

The [admission rehearsal brief](ac01-test-only-admission-rehearsal.md) and
[portable packet](ac01-test-only-admission-evidence.json) record a complete local
fixture prepare/submit/merge/finalize path, a retained failed-gate path and four
production-boundary refusals. The actual input is the existing single factory
extension candidate; the legacy energy clones and source canonical manifest are
unchanged. Native/toolchain/forge/reviewer stages are explicitly fixtures, with
no independent signoff, live Manager loading or production approval/release.
The earlier genuine nominal execution and scoped acceptance remain separate.
