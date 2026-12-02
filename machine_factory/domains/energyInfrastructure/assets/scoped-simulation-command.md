# Scoped simulation command prerequisite

This trusted-owner Python gateway binds a random in-memory one-use capability to
one asset, one setpoint, one opening-state digest, native grant scope and current
source hashes. It accepts no caller-supplied native qualification flags. It checks
durable authority and expiry before and after asking the actual native validity
gate and consumes the capability before evaluation. Early denial makes zero
STEP adapter calls; a late refusal rolls back the durable simulated plant. Any adapter exception or uncertain
completion consumes the capability; no automatic retry exists.

The live adapter operates on an explicit durable TEST_ONLY held-interval plant.
Its single 2 kW discharge should leave 4.375 kWh and zero PCC power. An independent
Python Decimal oracle checks energy, counters and revision. Journal reconstruction
provides persistent simulated readback, not independent physical measurement.
The older fixed fresh-plant adapter remains available to in-memory unit fixtures.
Both use trusted local Node processes; neither is a deployed transport conduit
or remote command endpoint.

Run the live signed mTLS/native probe from the repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_scoped_simulation_command.py \
  --test-only --cpp-root ../RealityEngine_CPP --ci-root ../RealityEngine_CI \
  --localai-root ../localAIStack
```

The probe builds the current C++ core and uses the existing isolated CI-issued
PKI, signed SunSpec acquisition, mTLS projection and durable owner. It verifies
one actual adapter dispatch plus cold-native, altered-setpoint, native HOLD,
lease-expired and owner-revoked zero-call denials; replay adds no second call.
Raw output belongs outside source. No running universe is stopped.

Limitations: observation qualification and the storage opening state are separate
synthetic fixtures. Native callbacks still express simulation eligibility, not
an operating-command permission. The adapter launch is not atomic with native
lease/owner checks; clock/authority changes after the last check are not fenced
across separate authority and plant databases. Local read-only journal
reconciliation is available; independent physical readback, deployed identity,
dynamic electrical protection, multi-engine command
qualification or reviewed engineering envelope. These are required follow-up
work before integrated AC01. No operating command API is implemented, and all
43 integrated cases remain NOT_RUN with controlAction DENY.

## Durable command intent fence

The live probe now supplies an explicit private CommandIntentStore to each fresh
test scenario. It commits the exact command hash and owner-scope hash as PENDING
before native evaluation or STEP adapter entry. A checked simulator receipt is
committed as ACKNOWLEDGED. Both states permanently consume the single-command
slot. Reopening or reconstructing a gateway cannot clear or reuse it. Existing
in-memory-only unit fixtures remain supported when no store is supplied.

A pre-dispatch denial can therefore leave a conservative PENDING row even when no
adapter was called. PENDING asserts uncertainty, never execution or nonexecution.
No recovery method grants a new capability or automatically retries. Read-only
reconciliation reports matching local simulated history without clearing intent. The live probe reopens the successful acknowledgement and proves that
a reconstructed gateway makes zero additional adapter calls. Separate tests use
an actual abruptly exiting process after reservation and verify its pending row.

SQLite FULL synchronous transactions, exclusive creation, private owner-only
files and fail-fast writer locking reuse the durable simulator's storage rules.
Runtime files live outside source. Missing, corrupt, permissive or wrong-scope
stores fail closed; they are not automatically reseeded. This is local process
crash evidence, not an in-commit power-loss qualification, authenticated hardware
receipt, malicious same-user defense or independent anti-rollback store.
Atomic authority/plant commit across databases remains open. All 43 cases stay NOT_RUN.

## Durable plant transaction and read-only reconciliation

The live probe now uses the existing private durable storage simulator rather than
creating a new plant for each adapter call. The gateway binds its reserved intent
to the exact private plant path/run identity and command. The simulator holds its
SQLite writer transaction while checking live native/owner authority before
simulation evaluation and again before committing candidate journal state. A
refusal or callback exception rolls back candidate state and leaves intent PENDING.
The original unfenced simulator step remains an explicit offline component API.

The read-only reconciler reconstructs the complete source-bound plant journal and
matches an applied event to the exact command and plant binding. It reports a
matching simulated completion or UNRESOLVED. It never executes a step, changes
intent acknowledgement, clears a slot or grants permission. Absence of a match
is not proof that no external effect occurred. The private path binding is not a
hardware identity and does not protect against a same-user replacement/rollback.

These checks close the solver-duration authorization gap for the local simulated
state transaction. They do not make authority revocation and plant commit atomic
across separate databases: revocation can still race after the final callback.
No physical actuation, electrical solver/protection or AC01 admission is implied.

The durable adapter binds prestate through the command snapshot digest and reads
poststate separately after commit. It avoids a redundant pre-dispatch journal
reconstruction. The probe acquires a new signed observation immediately before
the positive bounded transaction; it never extends or refreshes the native lease
inside simulation. If evaluation outlasts that lease, commit must be refused.
