# Four bounded continuation steps

1. **State-bound preparation.** `prepare_committed_continuation` accepts only the
   exact source-replayed first charge, journal commitment and sim.1 state token:
   3.825 kWh stored and 3 kW PCC import. The next command requests -1 kW storage
   power for the existing quarter-hour simulation interval. Opening-only profiles
   retain their guard. The prepared adapter pins the exact prefix and checks it
   inside the plant transaction; preparation grants no native authority.
2. **Dead capability refusal.** A dedicated owner qualifies fresh observations,
   mints a real capability, reserves its own PENDING intent and terminates with
   exit 79. Its native workers must exit. After explicit durable quarantine, a new
   qualified owner presents that old capability to its own gateway. The stale probe holds the asset and command identical; only the token differs.
   The token mismatch must occur before intent reservation, sensor reads or adapter entry;
   the rejected gateway is consumed and cannot accept its own token afterward.
   A private 0600 `.capability` handoff is excluded from retained report archives.
3. **Fresh protected continuation.** Another process starts cold, prepares before
   short-lived qualification and receives a fresh signed meter observation. Its
   C++/Lisp/Scala voters and mandatory non-voting Rust/Go followers must agree at
   qualification and all three command authorization points. Two fresh signed
   protection samples arrive over pinned mTLS. The held authority fence and
   prepared SQLite transaction append exactly one new event; the new separate
   intent is acknowledged only after checked readback. Reusing that gateway must
   refuse before another adapter call. Old pending and original acknowledged
   ledgers remain unchanged. Preparation uses a separate collector/sensor identity
   and preserves prior revocations.
4. **Independent durable and accounting checks.** A fresh child inspects the two
   committed events, pending old intent and exact new ACK receipt. Only the new
   already acknowledged command is probed for component idempotency; conflicting
   payload and ACK rewrite must refuse. The child does not restore a lease or
   capability or dispatch new work. Retrospective factors are acquired over pinned
   mTLS with the existing request-bound evaluator. Omitting either event's factor
   must refuse. Independent Python Fraction checks require 4.05 kWh stored,
   0.5 kWh charge input, 0.05 kWh conversion loss, 450 g carried emissions,
   1.5 kWh PCC imports and 150 g import emissions at 100 gCO2e/kWh.

The joint runner executes these steps after the separate observation-only restart
probe. Failure stops the profile; commands and ambiguous PENDING work are never
retried. Each owner uses a fresh enrollment, inbox, epoch, native handles and command
scope. Fresh qualification/command deadlines remain one second. Explicit quarantine
is supervisor action, not automatic failure detection or distributed atomicity.

This supports one declared TEST_ONLY sim.1 -> sim.2 charge under generic simulated
hardware and electrical/protection limits. It does not establish arbitrary continued
control, automatic failover, deployed quorum, physical truth or domain admission.
Continuation crash-window injection and independent admission review remain further
work. The original 43-case admission ledger is unchanged.
