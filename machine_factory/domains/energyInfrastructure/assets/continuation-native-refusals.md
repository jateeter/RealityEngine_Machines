# Four native continuation refusal cases

Each TEST_ONLY case uses a separate private fork of the same actual native-committed
sim.1 prefix and fresh enrollment, inbox, relay, signed source, intent and five native
handles. A new owner first refuses from cold gates, then qualifies a fresh signed
meter observation over pinned mTLS. Preparation precedes the one-second native lease.

1. **Required follower loss during the held continuation.** At the final protected
   authorization, after two signed protection samples and real SQLite candidate
   UPDATE/readback, terminate only the task-owned Rust worker. C++/Lisp/Scala must
   retain their agreeing positive decision, but the missing mandatory non-voting
   follower stops authorization. No follower or majority can repair that refusal.
2. **Follower divergence at the same held boundary.** Deliver a declared unsigned
   TEST_ONLY hold frame directly to the actual Go worker. Its actual native state
   must deny while the three voters and Rust still agree. This is negative fixture
   mutation, not an accepted signed observation or substituted native answer.
3. **Held owner revocation.** Revoke the actual enrollment in the held authority
   transaction at the Lisp worker's final owner callback. C++ has reached its
   positive callback; Lisp/Scala must return OWNER_INVALID_AT_USE. The partial vote
   cannot authorize any follower. Revocation must survive the plant rollback and
   a fresh-process authority reopen; the old enrollment cannot be regranted.
4. **Elapsed native lease, with a live durable owner.** Let the real one-second
   native lease elapse before constructing a normal fresh one-second command.
   All five runtimes must return SOURCE_OR_LEASE_INVALID without another callback.
   The durable owner remains active through inspection, the fanout is not revoked,
   and there are no adapter calls or protection reads. The supervisor retires this
   enrollment explicitly afterward; lease expiry is not owner revocation.

The first three cases require BEGIN/CANDIDATE_UPDATED/ROLLED_BACK, a verified
speculative candidate and two successful independent protection decisions. The
native reason must refuse before the command deadline or writer lifetime expires.
Each consumed gateway must refuse replay before more adapter work. Every case
retains exactly one committed source event and an unchanged, unacknowledged PENDING
intent. No pending command is cleared, resubmitted or automatically retried.

Distinct fresh inspectors validate the native vote/follower history, exact owner
revision, plant binding, pending record and original prefix without executing STEP,
writing ACK, restoring a native lease or minting a capability. Independent Fraction
accounting and request-bound factors acquired over pinned mTLS retain 3.825 kWh,
425 g carried emissions and 0.75 kWh PCC imports; missing the event factor refuses.
Original plant/intent records remain unchanged. The separate successful continuation
still runs after this matrix, so negative cases do not replace positive verification.

These are bounded generic simulated cases, not arbitrary fault coverage, automatic
failover, deployed quorum, physical truth or domain admission. Rust and Go remain
mandatory non-voting followers. The original 43-case admission ledger is unchanged.
Further work includes independent protection-source faults during continuation and
requalification after refusal under a new owner scope.
