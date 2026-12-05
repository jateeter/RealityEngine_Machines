# Twenty protection refusals across four recovery origins

The dedicated origin uses the fixed `protection.refusal.*` epoch namespace; the
earlier regression matrix retains `continuation.refusal.*`. Authority rejection
of duplicate certificate/epoch enrollment remains mandatory.

This TEST_ONLY extension uses four dedicated native-refused plant forks: held
required-follower loss, held follower divergence, held owner revocation and native
lease expiry. Every original owner is explicitly retired, including the lease-only
origin. Five subsequent attempts on each unchanged sim.1 fork produce 20 total
combinations, adding 15 beyond the original follower-loss lineage.

The fixed identity map uses stable origin ordinals o0..o3 for recovery epochs and
origin-specific command IDs (the original o0 command IDs remain unchanged). All
20 command IDs, epochs, writer revisions and inboxes must be distinct; four plant
bindings must differ. The native-refusal origin, not a caller-selected label,
determines the prepared profile. Earlier PENDING intents are retained and never
submitted, acknowledged or rebound.

Each attempt cold-refuses, qualifies a new signed meter observation through three
native voters and mandatory non-voting Rust/Go followers, then acquires two signed
protection samples through pinned mTLS. The first sample permits a speculative
SQL update and transaction readback. The second carries one declared fault:

| Case | Actual refusal | Durable source sequence | Relay after rollback |
| --- | --- | --- | --- |
| Tampered signature | P-384 signature verification | 1 | CLOSED |
| Exact signed replay | Replay exclusion | 1 | CLOSED |
| Stale signed timestamp | Clock/freshness check | 1 | CLOSED |
| Incorrect signed state binding | Independent relay state match | 2 | CLOSED, HOLD |
| Signed late frequency fault | Independent frequency protection | 2 | OPEN, latched |

Wrong-state injection deliberately normalizes only a copied snapshot diagnostic,
allowing the unchanged RAW signed mismatch to reach the independent relay. Wire
and received evidence must match exactly; the source and relay are never given a
normalized or caller-verified sample. No production validator is bypassed.

All five must roll back after CANDIDATE_UPDATED, preserve the one-event journal,
leave the new intent PENDING, and refuse consumed gateway replay. Four native
rounds (cold, delivery, initial command and first protected check) must agree;
the bad second sample must prevent the final authorization. Deadline expiry,
writer expiry, changed source or missing native member cannot substitute for the
specified refusal.

After each explicit retirement, a fresh process reopens the plant, signed source,
relay and all earlier pending ledgers without executing a command or restoring a
lease. Independent request-bound mTLS factor acquisition checks 13 exact Fraction
values per case: 3.825 kWh stored, 425 g carried emissions and 0.75 kWh PCC imports.
Missing the original factor must refuse. These are alternative histories, never
additive facility totals.

The genuine frequency trip runs LAST on EACH lineage. No command or recovery is allowed on that lineage afterward;
its persisted OPEN latch is inspected read-only and is never automatically reset.
The separate original continuation/recovery suites remain regressions. This is
bounded generic simulated evidence, not physical equipment certification, domain
admission, deployed quorum qualification or automatic failover.

Each completed lineage is checked read-only before later fault attempts: its exact
journal, all six retired PENDING owners and all relay snapshots (including its OPEN
trip) must remain unchanged. All four lineages are rechecked at completion. Exact
four-by-five coverage is required; a missing origin, missing fault or reused plant,
command, epoch, writer revision or inbox cannot be reported as a complete matrix.
All 260 accounting checks and 20 missing-factor refusals are required (195 checks
and 15 missing-factor refusals belong to the newly added combinations). The separate
original plant and its reconciled intents must remain unchanged. These are four
alternative synthetic histories, never additive facility accounts or standards
class completeness evidence.
