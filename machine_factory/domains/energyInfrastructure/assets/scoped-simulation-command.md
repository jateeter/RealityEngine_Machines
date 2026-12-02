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
inside the simulator. There is no crash-persistent command intent, distributed
lock, deployed identity, dynamic electrical protection, multi-engine command
qualification or reviewed engineering envelope. These are required follow-up
work before integrated AC01. No operating command API is implemented, and all
43 integrated cases remain NOT_RUN with controlAction DENY.
