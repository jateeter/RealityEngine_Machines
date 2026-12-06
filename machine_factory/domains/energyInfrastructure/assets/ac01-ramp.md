# AC01 time-domain ramp component

The [generic response profile](ac01-ramp-profile.json) and
[Node simulator](../tools/simulate_ac01_ramp.mjs) model continuous, piecewise-linear
storage power following the five pinned AC01 targets. The simulator waits 500 ms,
then moves at at most 1,000 W/s. It emits 250 ms samples for the first five seconds
of each interval and a compressed constant-power hold through 900 seconds.
The compressed hold is refused unless the target was reached first.

These are declared, **unreviewed generic assumptions**. They are not manufacturer
ratings or normative IEEE/IEC tolerances. Required hardware remains simulated.
Engineering review is PENDING and operating control remains DENY.

## Independent response and energy checks

[Python Fraction arithmetic](../tools/ac01_ramp.py) derives a continuous clipped-ramp
antiderivative independently of the Node sampled recurrence. It splits integrals
at storage-power and PCC-power zero crossings, so charging/discharging and
import/export are accounted separately. Conversion efficiency is applied to the
appropriate direction; the two directions cannot be netted before losses.

All 110 samples are checked against the independent power, PCC, stored-energy,
import/export, charge/discharge and conversion-loss oracle: **886 numeric checks**,
including the six final totals. The verifier additionally checks sample coverage,
power/PCC/reserve bounds, maximum observed slew and persistent settling within
50 W by 4,000 ms. Continuous power is monotone between the declared breakpoints;
energy extrema at storage-power zero are checked explicitly.

| Target change, kW | Settled at, ms | Maximum sampled slew, W/s |
| --- | ---: | ---: |
| -4 to -4 | 0 | 0 |
| -4 to -1 | 3,500 | 1,000 |
| -1 to 2 | 3,500 | 1,000 |
| 2 to 3 | 1,500 | 1,000 |
| 3 to 0 | 3,500 | 1,000 |

The exact dynamic totals are 9,907/3,600 kWh imported, 1/4 kWh exported,
4,507/3,600 kWh charge input, 5/4 kWh discharge output,
15,757/36,000 kWh conversion loss, and **3.16425 kWh closing stored energy**.
The held-interval plant's 3.1625 kWh is a different model result; substituting it
for the dynamic trace fails verification.

## Native command-target replay

The [runner](../tools/run_ac01_ramp.py) can use the pinned fixture alone or join a
retained, SHA-pinned actual native AC01 report. For native target replay it checks
the retained source commit, original manifest and scenario bytes from Git, all
five observed target commands and their utility-request/transport bindings, and
the nine recorded independent checks per command. It then simulates those same
targets through the time-domain model.

This is **offline replay of targets**, not replay of capabilities or a dynamic
execution of the native commanded plant. The actual native run still used the
held-interval storage model. Its energy state, meter counters and protection
samples are not reused as dynamic state or relabeled as ramp measurements.
A report digest supplies integrity, not independent admission authentication.
No native worker, actuator, service or network is started by the ramp runner.

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_ac01_ramp.py \
  --test-only --output /private/tmp/new-ac01-ramp-result.json
```

To join native targets, also supply `--native-report /absolute/report.json` and
`--native-report-sha256` with the separately verified retained-report digest.
Output must be a new path outside the sealed domain package. Even after successful
component execution the runner exits **2**: full AC01 is blocked. It cannot update
the case baseline, promote AC01_RAMP, invent engineering approval or admit a domain.

## Remaining integration and qualification

The time-domain state must next replace the held-power evolution in the commanded
plant, including durable state representation, independent meter quantization,
source observations and protection inputs. This must preserve one-use utility
intake, command authority, one-second native leases, rollback and recovery rules.
Only then can a fresh actual native run establish end-to-end dynamic response.
The profile and tracking/settling tolerances still need engineering review.

Electrical network dynamics, voltage/frequency transients, breaker/PCC coupling
and final operating-domain Source/action/service qualification remain separate
gaps. A generic actuator ramp does not establish grid stability or continuity.
