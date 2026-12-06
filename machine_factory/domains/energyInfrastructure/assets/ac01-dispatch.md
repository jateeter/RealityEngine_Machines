# AC01 criterion manifest and actual partial dispatch path

This is the first criterion-bound AC01 implementation, not a complete AC01 pass.
The fixed [scenario](ac01-dispatch-scenario.json) joins the existing actual
source-bound storage simulator, five-runtime observation qualification, scoped
one-use command gateway, prepared durable transaction, signed pinned-mTLS
protection source, persistent independent relay and durable ACK/readback.
All required hardware remains simulated and operating control remains DENY.

The load/PV assumptions are fixed: 2 kW critical demand, 1 kW other demand and
1 kW PV. Utility requests come from an isolated authenticated synthetic service
whose signed messages select this pinned local fixture. This is project framing,
not an OASIS wire-protocol implementation or a real utility connection.
Each 15-minute held interval uses a fresh owner enrollment, inbox,
epoch, intent ledger and native handles; the same plant and persistent relay remain.
The gate retains its original one-second command/native lease bounds. The source
and initialization/journal prefix must match; old ordinals cannot be retried.

| Step | Storage command kW | Utility/PCC kW | Stored energy kWh |
| --- | ---: | ---: | ---: |
| 0 | -4 | 6 | 4.5 |
| 1 | -1 | 3 | 4.725 |
| 2 | 2 | 0 | 4.1 |
| 3 | 3 | -1 | 3.1625 |
| 4 | 0 | 2 | 3.1625 |

Independent Python Fraction arithmetic predicts 2.75 kWh imports, 0.25 kWh
exports, 1.25 kWh charge input, 1.25 kWh discharge output and 0.4375 kWh conversion
loss. Python independently reads the selected big-endian SunSpec 203 W/scale and
cumulative Wh fields. Unknown/sentinel, excessive scales and malformed framing
refuse. The Node simulator's own calculations cannot supply the independent oracle.
These are alternative software-fixture quantities, not measured physical outcomes
or a carbon reduction claim.

Each command must cold-refuse before a fresh signed meter qualification, then
obtain agreement from C++/Lisp/Scala voters plus required non-voting Rust/Go at
all three command checks. Two fresh signed protection reads guard the SQL
candidate/commit. Checked ACK, exact journal prefix, target meter readback and
gateway replay refusal are retained. No model verdict, caller verified flag or
restored lease can authorize dispatch. All selected engine source manifests/heads
must remain unchanged throughout execution.

After all command workers have stopped and owner enrollments have been retired,
a separate signed protection-channel sample asserts a 61 Hz fault and unavailable
control paths. The actual persistent relay must go from CLOSED to latched OPEN
and survive reopening. No later command is issued and the plant journal remains
unchanged. Control-path loss and electrical quantities are explicit simulated
assertions; the protection channel remains separate and available. An OPEN latch
is not modeled as electrical breaker/PCC actuation or service continuity.

## Complete-case blockers remain explicit

- Generic engineering/fidelity review is pending; no reviewer identity is invented.
- The default mode uses held steps; explicit
  [durable ramp mode](ac01-durable-ramp.md) integrates the time-domain response into
  the commanded plant. Engineering review of its generic response/settling
  assumptions and tolerances remains pending. The standalone
  [ramp runner](ac01-ramp.md) remains offline target replay.
- The explicit [electrical/service mode](ac01-electrical-service.md) now provides a reduced RMS RC network and breaker-to-PCC coupling; engineering fidelity review remains pending.
- The explicit [operating-service candidate](ac01-electrical-service.md) joins actual native PE Source provisioning, activation/expiry/retirement, signed utility intake and durable action completion. Production activation, full protocol qualification and corpus admission remain separate.

## Authenticated synthetic utility intake

[Utility intake](../tools/ac01_utility_source.py) consumes a detached signed
request obtained through [the utility peer](../tools/utility_tls_peer.py).
Both ends require TLS 1.3, CA/IP verification, profile cipher/key exchange and
bilateral certificate pins, using the existing CI PKI and localAI TLS contexts.
The signer is the pinned utility leaf. Requests bind the scenario and factory
candidate hashes, plant identity, exact state and journal prefix, command ID,
ordinal, power and PCC target. They cannot select an arbitrary actuator command.
Each owner verifies and durably consumes its request before preparing dispatch.
Missing requests, altered signatures, stale/future timestamps, caller verification
flags, wrong scope and reordered/replayed steps refuse without a plant write.

Utility intake accepts requests no older than 120 seconds using host time. This
schedule-intake limit never extends the separate one-second native command lease
or substitutes for its fresh state, owner, source and protection checks. The
15-minute simulation interval is a third, separate clock.

The utility inbox transaction is not atomic with plant commit. A consumed request
followed by a crash or refusal stays consumed; restarting cannot automatically
retry it. Reconciliation must decide the outcome from the retained intake,
command-intent and plant records. Private-directory integrity is assumed; local
database rollback by an authorized host user is not prevented cryptographically.

The [standalone probe](../tools/run_ac01_utility_probe.py) performs an actual
ephemeral TLS exchange, detached signature verification and durable replay refusal.
It also refuses wrong server pins, unapproved/missing/revoked clients, TLS 1.2, a
non-profile suite and plaintext before the request producer runs. It starts no
engine or adapter and does not establish complete AC01_SERVICE acceptance.
The native runner retains both transport endpoints and the consumed request
receipt beside each actual command ACK and independent meter readback.

The manifest covers all ten declared criterion IDs and pins the original AC case
specification and generic profiles. Missing criteria, changed arithmetic, invented
review or relabeling a held step as ramp evidence must refuse. Independent
admission review remains separate from all software observations.

## Run modes and exit status

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_ac01_dispatch.py --preflight
```

Preflight prints the criterion blockers, starts zero native workers/adapter calls
and exits **2**. Actual partial execution requires `--test-only --run-partial` plus
the same pinned engine/compiler/tool flags as `run_joint_plant_control.py`, and a
new private `--work-dir` outside all source repositories. It builds actual workers
and executes the bounded path; it never uses unit-test spies as native decisions.
After successful partial execution it STILL exits **2**, with
`partialExecutionStatus: EXECUTED_PASS`, `executionStatus: BLOCKED_NOT_EXECUTED`
and `completeCaseExecuted:false`. That status means the complete AC01 case has
not executed to acceptance; the retained partial observations are real and separate.
An unexpected execution mismatch exits nonzero with a failure artifact; no failed
or ambiguous command is retried. A complete-case runner may not treat partial
success or expected exit 2 as release success.

`cases.json` and indexed execution history are unchanged. A full AC01 candidate
receipt requires the missing complete-case requirements above, exact staged
sources and the relevant review; this implementation cannot auto-promote a case
or grant corpus admission. Runtime artifacts stay outside the sealed package;
private keys and capability files must not be published as review evidence.
