# AC01 dispatch/readback rehearsal

Run from the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_ac01_dispatch_rehearsal.py --test-only
```

This executes the existing Node storage component in a separate process and checks
its receipt against a subsequent simulator observation with a Python Decimal oracle.
The fixed scenario applies discharge, charge and idle, then rejects a stale state
snapshot, an excessive setpoint and a latched protection block. The oracle checks
stored energy, separate import/export counters, PCC power, interval time, revision
and unchanged plant state on denial. Three applied intervals end at 4.600 kWh.
The initial 5 kWh and seeded meter counters are synthetic parameters. Expected
values are independently calculated; this is not an independent physical sensor
or a power-flow solver. No time-based ramp, voltage/frequency dynamics or electrical
protection response is established by the injected protection label.

The report includes source-manifest and runner hashes and a trace digest. Those
are reproducibility checks, not signed admission evidence. Retain generated JSON
outside source. The fixture has no network listener, credentials, user-selected
commands or device access. The trusted local process may advance only its own
in-memory simulated plant. It provides no authenticated command capability.

AC01 remains NOT_RUN. To qualify it, connect authenticated observation/native
Source/PE/RE gates to scoped command execution and durable readback reconciliation;
review operating envelopes; add independent protection, ramp and network behavior;
and execute the complete case with authentic evidence. Existing authenticated
native-worker tests are separate prerequisites and are not invoked by this runner.
All 43 integrated cases remain NOT_RUN; controlAction remains DENY.
