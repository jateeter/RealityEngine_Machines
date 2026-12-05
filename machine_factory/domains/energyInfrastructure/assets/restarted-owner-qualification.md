# Committed-state owner restart qualification

The TEST_ONLY joint plant runner additionally terminates an actual owner process
with exit 79 after fresh five-runtime qualification and a reserved PENDING intent.
The auxiliary projection listener is stopped first; no native cleanup runs. Its
C++ handle dies with it; four external
workers must terminate after their owner connection disappears. The supervisor
explicitly revokes the dead owner's durable enrollment before any new owner starts.
This is explicit quarantine, not automatic failure detection or a restored lease.

A separate restart collector certificate preserves the preceding transport suite's
intentional collector revocation. A separate owner with fresh native workers
exercises stale signed-frame refusal
through authenticated ingress. Its negative-test enrollment must be durably revoked.
A third owner uses a new enrollment, new inbox/epoch and five new native handles.
Its cold gate must refuse before a fresh signed observation acquired over pinned
mTLS qualifies all three voters and both mandatory non-voting followers. Old intent
slots cannot be reused or rebound to the new writer. Original known-rollback intent
records and the committed plant must remain unchanged. No command capability is
created, restored or dispatched in this observation-only probe.

`CommittedPlantSnapshot` requires a nonempty source-replayed journal, exact expected
journal commitment and current state token. Raw meter counters/power remain plant
values; the declared voltage/frequency fields remain a pinned generic electrical
overlay, not simulated electrical dynamics. Existing opening-only captures continue
to reject any nonempty journal. Restart snapshots refuse continuation-accounting
verification. Hash commitments establish consistency, not sensor authenticity.

Evidence is written under `restarted-owner/` in the private joint-run directory:
per-owner logs/results, native traces/audits, persisted inboxes and intent, and a
summary report. Failure is fatal to the joint runner. The owner request has a bounded
stdin body and uses trusted local paths; this is a test harness, not a remote service
or untrusted request API.

Passing establishes bounded restarted native *observation* qualification only.
It does not establish continued dispatch from `sim.1`, automatic failover,
consensus/deployed quorum, physical truth or domain admission. The next dispatch
extension requires an independently checked state-bound continuation profile,
fresh capability/protection checks, and no reuse of old ambiguous PENDING work.
