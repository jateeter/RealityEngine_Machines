# Scoped simulation command prerequisite

This trusted-owner Python gateway binds a random in-memory one-use capability to
one asset, one setpoint, one opening-state digest, native grant scope and current
source hashes. It accepts no caller-supplied native qualification flags. It checks
durable authority and expiry before and after asking the actual native validity
gate, consumes the capability before evaluation, and invokes only a fixed Node
adapter. Denial makes zero STEP adapter calls. Any adapter exception or uncertain
completion consumes the capability; no automatic retry exists.

The adapter creates a fresh, fixed TEST_ONLY held-interval storage instance. Its
single 2 kW discharge should leave 4.375 kWh and zero PCC power. An independent
Python Decimal oracle checks the energy, counters and revision. This is not a
persistent plant session or independent physical measurement. The trusted owner
can construct another object for another fresh fixture; no cross-object/global
command reservation is claimed. Standard streams are a local disposable test
process boundary, not a deployed transport conduit or remote command endpoint.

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
inside the simulator. There is no independent plant reconciliation, distributed
lock, deployed identity, dynamic electrical protection, multi-engine command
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
No recovery method grants a new capability, resolves plant state or automatically
retries. The live probe reopens the successful acknowledgement and proves that
a reconstructed gateway makes zero additional adapter calls. Separate tests use
an actual abruptly exiting process after reservation and verify its pending row.

SQLite FULL synchronous transactions, exclusive creation, private owner-only
files and fail-fast writer locking reuse the durable simulator's storage rules.
Runtime files live outside source. Missing, corrupt, permissive or wrong-scope
stores fail closed; they are not automatically reseeded. This is local process
crash evidence, not an in-commit power-loss qualification, authenticated hardware
receipt, malicious same-user defense or independent anti-rollback store.
Atomic in-adapter authority/lease fencing remains open. All 43 cases stay NOT_RUN.
