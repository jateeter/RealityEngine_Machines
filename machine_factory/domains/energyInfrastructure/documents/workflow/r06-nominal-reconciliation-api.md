# Pinned nominal reconciliation API and R06-C04 closure scope

This implements the explicit reconciliation procedure/API required by R06-C04.
It does not extend R01's operating envelope or satisfy R06-C05, AC01 overall,
independent review, certification or corpus admission. Those remain separate.

## Exact scope

The API profile is PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION: the original AC01
step-zero signed utility request, accepted dynamic-ramp/electrical initialization,
one local durable simulated plant and five owned, isolated, in-memory native
instances (owner C++, LSP, Scala, Rust, Go). At most one matching local STEP exists.
The original live owner records the host/boot identity, writer revision, original
processes and pinned instance-creation implementations before its abrupt exit.
The qualification runner additionally hashes actual worker creation configuration
and authenticated peer diagnostics before fault injection. Private session material
stays private. A copied checkpoint, changed boot, missing birth boundary, live or
unknown original process, changed source package or off-profile state refuses.

All five original processes must have ended and original-scope revocation must be
committed. An ended isolated process ends its in-memory Source instance; that is
not mislabeled as an explicit remove-source RPC. This terminal-lifetime disposition
is valid only for these pinned in-memory implementations, not persistent remote
Sources. PID reuse or a zombie is conservatively blocked. No process is killed by
the API. There are no external actuation bindings in this selected owner profile:
its actuator is the local durable simulator. Read-only utility/projection producers,
shared providers, physical assets and future BACnet/MQTT deployments are not retired.

Earlier complete-domain discovery and signed-connector work stays valid for wider
scopes. Its unqualified external coverage is not substituted into this nominal
route, and it is not an extra C04 blocker for this explicitly local profile.

## API

1. `NominalTarget.from_checkpoint(private_request_path, private_checkpoint_path)`
   validates the immutable original owner files, pinned bootstrap, scenario,
   package, Source/writer joins, same-host/boot capture and process inventory.
2. `prepare(target)` acquires the service writer reservation and read snapshots of
   authority, plant, intent (when present) and utility. It checks exact signed
   utility, original checkpoint, reconstructed local journal, command, intent/ACK,
   service and metering readback joins. It returns an immutable proposal digest,
   nonce, ten-minute expiry, exact evidence hashes and one outcome:
   ABORTED_NO_LOCAL_COMMIT, COMMITTED_ACK_MISSING_RETAINED or COMMITTED_ACK_PRESERVED.
   Numerical reconstruction verifies history; it does not call a plant adapter,
   dispatch a command or modify the journal.
3. An explicitly configured reviewer signs a decision over that exact proposal.
   Required fields retain principal, rationale, competence and conflicts. The
   signature uses the existing SHA384 envelope verifier and operator-pinned public
   key. The model/request cannot supply trusted policy. The shipped reviewer policy
   is empty; an existing certification appointment does not automatically grant
   disposition authority. Qualification uses clearly named fixture reviewers only.
4. `reconcile(target, proposal, signed_decision, trusted_policy, openssl=...)`
   rechecks expiry, signature, scope, every evidence hash, original process
   termination and committed revocation. It holds the read evidence locks until
   the service commit. An exact compare-and-swap appends the service retirement
   event and signed audit receipt in one FULL-synchronous SQLite transaction.
   It writes stage RETIRED and event ACCOUNTABLE_NOMINAL_RECONCILIATION, not an
   invented normal ACK or a claim that all Sources in the wider domain were removed.
5. `inspect_reconciliation(target)` recovers SQLite's normal transaction state and
   reads the committed receipt joined to exact service history/metadata. A duplicate
   approved request returns the same receipt without a second event. A conflicting
   decision refuses. After a lost post-commit response, inspect before retrying;
   expired approvals do not authorize new mutation.

Only the service database is written. The decision/audit row and retirement event
are atomic in that database; this is not distributed transaction processing.
Original intent reservations, missing/existing ACKs, utility cursor, plant and old
revocation remain unchanged. Old intents are never cleared or reused. A new grant,
Source, command or operating session still needs its own independent authorization;
retirement does not restore old permission or authorize automatic schedule restart.

## Qualification and acceptance

`test_nominal_reconciliation.py` uses real signatures, SQLite, the coupled local
simulator and actual isolated child processes. Its Source lifecycle events are
synthetic unit fixtures. It checks every durable state, unauthorized/tampered/
expired approvals, stale plant/utility, live or unrevoked owners, missing intent,
changed host/input, conflicting/duplicate/concurrent callers, evidence-lock
contention, audit corruption and old-intent/old-enrollment reuse refusal. Six
abrupt-exit points cover decision validation, evidence capture, audit insertion,
service update, before commit and after commit. Pre-commit exits leave the original
scope blocked with no audit; post-commit exit preserves both retirement and receipt.
No pre-commit crash is acknowledged as successful.

`run_nominal_reconciliation.py` uses the existing real crash/inspection drivers,
adds original-live-owner process capture, then calls this API for F01–F08, all four
F09 faults and both F10 origins. One verified reference-worker build may be reused;
state, identities, PKI and processes remain fresh. Every case must prove explicit
retirement, durable readback, idempotent retry and unchanged plant/intent/utility/
authority bytes. The test harness's signed approval is not the owner's engineering
disposition. Successful bounded qualification exits 2; no complete AC01 schedule
or current-main five-voter release qualification is claimed.

Run with the ordinary coupled reference arguments, --test-only --run-partial
--dynamic-ramp --electrical-coupling --operating-service and a fresh private work
folder, RE_FREE_PORTS=true and caffeinate. Preserve failed steps and logs. Freeze
source/manifest before execution. Private owner data and signatures remain in the
approved protected store; publish safe source-pinned summaries and reproduction
instructions, not credentials. Owner-private stores/objects and local clock remain
unqualified against hostile-owner rollback or independent time certification.

When all native origins and transaction fault tests pass, C04 is technically ready
for accountable acceptance in this pinned nominal scope. Record that reviewer
choice separately; do not infer it from this worksheet, passing tests or a fixture
signature. C05/release gates are not folded into C04 closure.
