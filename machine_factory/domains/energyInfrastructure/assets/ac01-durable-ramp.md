# Durable AC01 ramp integration

`run_ac01_dispatch.py --test-only --run-partial --dynamic-ramp` selects the dynamic
plant while retaining the existing explicit pinned-engine/toolchain arguments and
a new private work directory. Omitting `--dynamic-ramp` retains the held model.
Both modes still exit **2** after successful partial execution because complete
AC01 acceptance and engineering review remain open.

## Durable state, receipts and meters

[The dynamic simulator](../tools/durable_ramp_simulator.mjs) is selected only by
`TEST_ONLY_DURABLE_AC01_RAMP_INITIALIZATION`: an explicitly pinned original
opening plus the response-profile SHA256. The ordinary
[execution journal](../tools/storage_execution_journal.mjs) records this mode as
schema **1.2.0**. Existing 1.0.0/1.1.0 journals retain their held-model behavior;
mode/header substitution refuses during reconstruction. This internal TEST_ONLY
format is not a new admitted machine or an accounting-format compatibility claim.

Each actual command solves the declared continuous response before acquiring its
fresh command qualification, then commits its complete dynamic receipt through the
existing prepared transaction. Journal reopening recomputes every applied step
and compares actual receipts, not just hashes. A changed target, step, profile,
exact state, sample or receipt cannot silently reconstruct.

The fixed response profile permits exact integer energy ticks of
**1/7,200,000,000 kWh**. Cumulative charge/discharge, loss, import/export and stored
energy retain their full exact values. The simulator rejects unsupported integer
resolution and unsplit zero crossings rather than guessing or silently rounding.
Samples are produced at 250 ms intervals through five seconds, followed by an
explicit already-settled hold through 900 seconds. Power/PCC/reserve bounds are
checked throughout this declared model trajectory before commit.

SunSpec cumulative counters expose the floor of the full cumulative energy at
0.01 Wh resolution. Fractional residuals stay in the exact durable state: they
are not discarded independently at each command. Stored-energy readings supplied
to the existing protection interface use the floor at 0.000001 kWh. Both rounding
rules are explicit in the observation and independently checked. The exact state
participates in the state hash, so two states with the same displayed meter value
do not gain interchangeable command authority.

## Source, protection and command joins

The factory Source snapshot now accepts the explicit dynamic journal. Its raw
meter values and stored-energy projection come from the actual reconstructed
plant. Signed utility requests bind the actual plant/state/journal; held/dynamic
mode substitution refuses before utility intake. Signed protection reads use the
same committed dynamic state and remain bound to its state hash. The existing
relay's constant-power request screen remains an additional check; it is not
relabeled as a dynamic forecast. The exact prepared trajectory independently
checks its full modeled envelope, including cases such as discharge during a
down-ramp to a zero target.

The same one-use gateway, owner/inbox/epoch/intent separation, one-second native
lease, required follower agreement and serialized protection/authority/plant
transaction remain. A late authority refusal or signed frequency trip rolls back
the tentative dynamic state. A consumed utility request stays consumed: rollback
does not authorize a retry. Reopening cannot restore an old command capability.
The unchanged command-intent ACK size bound applies to dynamic receipts as well.

## Independent verification and limits

[Python analytical checks](../tools/ac01_dynamic.py) independently verify the
actual durable journal: all 110 exact trajectory samples, raw power/counters and
protection projections (**990 checks**), plus the separate response/energy oracle
(**886 numeric checks**). The native runner checks each actual command ACK,
display/exact state and quantized cumulative meter readback, and verifies the
whole dynamic journal before reporting partial success. This is fresh dynamic
execution, not the earlier offline replay of held-model command targets.

The simulation uses compressed logical intervals. It is not a real-time physical
device controller. Voltage/frequency remain explicitly pinned generic fixtures
except when a signed synthetic fault is injected. There is no electrical network,
inverter switching, breaker/PCC coupling or stability/continuity inference.
Response delay, slew and settling assumptions remain unreviewed generic values.
Engineering approval and final operating-domain Source/action/service integration
remain required; no complete AC01 pass or domain admission is generated.

The dynamic mode intentionally accepts only the pinned five AC01 commands. Its
existing held-model risk/accounting workflows are not automatically extended to
this mode; unsupported dynamic risk-assessment operations refuse.
