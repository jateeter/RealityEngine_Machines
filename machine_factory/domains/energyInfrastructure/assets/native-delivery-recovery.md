# Native delivery recovery fence

Authenticated TEST_ONLY ingress now records a durable `PENDING` delivery intent
before consuming a receipt. The intent binds receipt sequence to writer grant
revision. After verified consumption and a successful native return, ingress
commits `ACKNOWLEDGED` before returning to its caller. Receipt consumption and
native execution are separate boundaries; this is not a distributed transaction
or an exactly-once native delivery claim.

A process can die after consuming a receipt but before invoking the core, or
after invoking the core but before recording acknowledgement. Both leave an
uncertain intent. New ingress construction checks the inbox's intent table and
revokes the enrollment if any pending entry exists. It refuses to bind a new
native owner. The owner must explicitly requalify a fresh inbox/simulator epoch
and enrollment using fresh acquisition; the old intent is retained as evidence.
No automatic retry, receipt replay, recovered native frame or restored lease is
provided. Loss of a sample is preferable to replay of an uncertain outcome in
this bounded simulation path.

A synchronous validation refusal before consumption can remove its unconsumed
intent: there was no native outcome. Once consumed, an unsuccessful native call
or acknowledgement leaves the pending intent and revokes the grant. A committed
acknowledgement still cannot make the consumed receipt replayable, and a fresh
native core begins without a valid source lease or prior callback count.

The table is created with new inboxes. There is no implicit migration or recovery
of old stores: source/configuration pins change, and old configuration is refused.
Use the explicit fresh-scope/quarantined recovery workflow. This local intent
record is not an external anti-rollback authority and does not prevent privileged
rollback or modification of the entire installation.

The explicit probe builds the current C++ library into a private temporary
location, then uses actual mTLS SunSpec software bytes, detached simulator
signatures and the native RE/PE candidate. It kills disposable owner processes
after intent commit, after consumption commit, after native invocation and after
acknowledgement. The first three must fence restart and revoke the enrollment.
The acknowledged case must start with zero callbacks/no lease and refuse replay.
Each case then explicitly enrolls a fresh scope and verifies one fresh native
simulation callback and a committed acknowledgement.

```bash
python3 tools/run_native_delivery_recovery_probe.py --test-only \
  --cpp-root /path/to/RealityEngine_CPP --ci-root /path/to/RealityEngine_CI \
  --localai-root /path/to/localAIStack
```

This qualifies isolated single-owner, in-process candidate recovery checkpoints.
It does not qualify a deployed service, native quorum/fanout, external actuator,
power/disk failure, deployment rollback or integrated AC43. Control stays DENY;
no accepted-domain source activation occurs. All 43 integrated cases remain
NOT_RUN. Unit spies are separately named and do not replace the native probe.
