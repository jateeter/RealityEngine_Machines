# Energy command transaction scope and remote device fencing

The owner accepted this decision for the simulation-based Energy Infrastructure
addition, now assigned to suite milestone `release-v0.0.4`: retain local authority serialization, durable command
intent and read-only reconciliation. Do not introduce distributed transaction
infrastructure without a new requirement for indivisible updates across multiple
authoritative software stores. Complete acceptance of the local path and specify
receiver-enforced fencing before extending command execution to remote peers.

All required hardware remains simulated, generic templates remain permitted,
and every one of the 43 integrated cases remains required. This decision grants
no operating authority and does not mark an acceptance case complete.

## Local execution and acceptance

The authority reservation orders committed policy revocation against simulated
plant commit. Earlier committed revocation denies entry. Competing revocation
returns an explicit contention error; it is not queued or acknowledged. The
administrative caller must surface the failure and deliberately retry revocation
after release. It must never retry an uncertain plant command as a consequence.

Durable intent is consumed before dispatch. Acknowledgement records checked
readback; an interrupted or uncertain completion stays PENDING. Reconciliation
can identify a matching simulated journal event but cannot clear the command
slot, restore authority or automatically resume automation. Plant commit can
survive an interrupted authority clock transaction. This is a supported recovery
state, not a promise that both databases update atomically.

The existing component evidence includes source-bound signed acquisition,
native qualification, ordered revocation, transaction rollback, process-crash
windows and reconciliation. Integrated acceptance must still exercise those
behaviors with the actual candidate, reviewed limits, independent simulated
protection, declared deadlines and retained evidence. In particular, AC01,
AC12, AC14, AC16, AC19, AC20 and AC43 cannot be inferred from component tests.

## Remote peer contract required before remote execution

These requirements apply first to versioned simulated remote-device counterparts.
They are design obligations, not implemented remote capabilities or claims of
standards conformance. Field deployment is a separate qualification activity.

| ID | Receiver requirement | Required negative or recovery evidence |
| --- | --- | --- |
| RF01 | Bind authenticated issuer, asset, action, payload digest, owner epoch, fencing generation, unique command ID, expected state revision, policy revision and expiry. Reject unknown fields and unsupported operations. | Wrong issuer, target, units, action, revision and modified payload produce zero simulated actuator effects. |
| RF02 | Persist the highest authorized fencing generation per asset. Accept a new generation only from the designated authority. Validate the generation at the state-change boundary; a transport reconnect cannot reset it. | An older controller cannot write after failover, restart, replay or restoration of stale controller state. Generation authority and persistence are explicit. |
| RF03 | Enforce a short receiver-side lease and an authenticated time basis with declared uncertainty. Never compare unrelated process monotonic clocks. Unknown or excessive clock uncertainty denies new discretionary execution. | Delay before execution, expiry during evaluation, skew, loss of time trust and restart deny stale execution while independent local protection continues. |
| RF04 | Persist command ID and payload digest with the device's simulated effect or durable execution state. Same ID with a different digest is a conflict. A duplicate may return historical status but cannot cause a second effect or renew permission. | Lost reply, reconnect, duplicate delivery and crash on either side preserve one logical effect or explicit uncertainty. |
| RF05 | Distinguish receipt, authorization, execution acknowledgement and independently sourced readback. Bind all evidence to asset, command, generation and state revision. | Forged, delayed, wrong-command and synthetic-as-physical completion cannot close an unresolved operation. |
| RF06 | Reconcile unknown completion against current state before considering a new action. Compensation requires a new reviewed command and current safety checks; it is never a database rollback of physical effects. | Recovery cannot blindly repeat breaker changes, energization, load shedding or other non-idempotent actions. |
| RF07 | Keep protection and engineered fallback local to the simulated device. Revoked, partitioned, overloaded or model-unavailable command paths cannot disable protection or implicitly authorize a replacement controller. | Partition, split control, alert floods and controller loss preserve the declared safe behavior. |
| RF08 | Exercise the selected secure-channel profile, receiver identity and certificate/session lifecycle on actual software peers. Retain measured channel and provenance evidence. | Unauthorized peers, retired certificates, wrong server identity and unsupported conduits are refused; configuration labels alone do not establish AC40. |

The per-device journal, fencing generation and effect boundary must be defined
for the selected protocol/profile. If that profile cannot support a required
semantic, its adapter must implement and test an explicit equivalent or reject
the operation. A central two-phase commit coordinator cannot supply missing
device-side semantics or reverse a physical action.

## Delivery order and exit evidence

1. Finish local integrated command acceptance, including explicit revocation
   contention handling, stale approval, bounded execution, unknown completion and
   independent simulated protection. Keep missing prerequisites visible.
2. Define the remote command and receiver persistence contracts against the
   selected generic asset/profile. Map RF01–RF08 to executable simulated peers
   before enabling a remote execution path.
3. Inject partition, failover, clock loss, stale generation, duplicate delivery,
   lost reply and crash windows. Retain actual deny/effect/readback traces and
   declared tolerances for the applicable acceptance cases.
4. Evaluate any future indivisible multi-store business operation separately.
   Introduce distributed transaction processing only after an explicit invariant,
   participating stores, failure semantics and owner-approved scope are recorded.

EI10 owns authorization/fencing, EI11 owns durable execution and reconciliation,
EI15 owns secure-channel evidence, EI16–EI18 own integrated/adversarial simulated
coverage, and EI24 owns recovery/requalification. Independent admission review
and the existing EI01–EI24 closure requirements remain unchanged.
