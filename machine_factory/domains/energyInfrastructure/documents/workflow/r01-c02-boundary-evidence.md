# R01-C02 boundary evidence qualification

R01-C02 remains OPEN. This work preserves the accepted fixed nominal simulation,
its exact limits, zero initial charge/import headroom, and all reviewer conditions.
No wider operating envelope, derating policy, hardware claim or acceptance is
introduced. A successful proposal screen cannot authorize a native command.

`tools/run_r01_boundaries.py` executes 28 actual proposal-screen checks with exact
independent rational expectations, eight actual fixed-scenario parameter refusals,
and fourteen canonical-mTLS signed utility/durable-intake checks. It retains
explicit layer labels, source hashes, refusal reasons and no-authority flags.
Output belongs in a new private directory outside source repositories. Python
3.15, the existing canonical TLS helpers and approved local OpenSSL are required;
no installation or global trust change is needed. Invoke with `--output`,
`--ci-root` and `--localai-root`.

| R01-C02 requirement | Supporting checks | Complete-path limit |
| --- | --- | --- |
| Charge/discharge | ±4 kW exact and 0.000001 kW outside | Nominal sequence reaches −4 and +3; +4 screening is not native dispatch qualification |
| Step change | 3 kW exact and 0.000001 kW outside | Nominal sequence has three 3 kW transitions; altered schedules remain unreviewed |
| PCC import/export | +6/−2 kW exact and outside | Initial nominal import reaches +6; RC transient and physical uncertainty remain separate R03/R04 matters |
| Reserve/capacity | Exact 3/10 kWh projections and outside; initial-state bounds | Boundary screens are not complete native energy-boundary executions; generic opening-state changes are refused |
| Changed inputs | +100 W load screen; load/PV/efficiency/opening/duration/prior-power scenario refusals; signed state/scenario/journal and extra-load substitutions | No changed-input operating permission or reviewed derating policy |
| Timing | State age inclusive at 2000 ms; proposal expiry exclusive; utility age inclusive at 120000 ms; stale/future utility refusals | These clocks do not substitute for the separate 1000 ms native command lease or simulated ramp time |

The retained five-step `run_ac01_dispatch.py --dynamic-ramp --electrical-coupling
--operating-service` runner can supply a fresh signed utility → Source → native
role agreement → authorization → plant transaction → readback trace of the
accepted nominal sequence. It still deliberately exits 2 and reports a partial
case. A fresh execution joins nominal evidence, not every screened boundary.
Engine source snapshots and binary provenance must remain explicit; an execution
against retained reference sources is not proof of current engine main.

Complete-path coverage still requires direct boundary/refusal traces on the
selected integrated path or an accountable, explicit restriction to the fixed
nominal scope. Do not silently convert component, intake or pre-native refusals
into full-case results. Recovery windows and interruption reconciliation belong
to R06-C04. Reviewer decisions, AC01 baseline, certification and admission remain
separate. The initial state-age fixture failure (proposal expiry coincided with
state age) is retained and corrected by independently extending only the proposal
window for the state-age probes.

The separate `tools/run_r01_native.py` entrypoint (with `--r01-boundaries`
and the coupled operating flags) adds nineteen real signed/TLS refusals
at the actual `prepare_profile` gate against the same live durable plant and
utility intake used by the five positive commands. Fifteen opening-state probes
cover power/step/PCC substitutions, changed state/journal, load/PV, reserve/capacity
opening-state substitutions, efficiency/duration and stale/future utility input.
A changed-state probe repeats at each subsequent prefix. Every refusal must leave
plant, relay and utility consumption unchanged and must prepare no candidate or
command capability. These are selected-gate refusals **before native owner
creation**, not claims that denied commands ran through voter or actuator stages.
Nominal positive commands still execute the actual native operating path.

The qualifier loads an isolated instance of the **unchanged hash-reviewed runner**
and delegates every valid request to its actual owner/worker implementation. It
adds real signed preparation-gate probes before that delegation; no voter,
authorization, actuator or readback response is mocked. The original runner and
review pins are preserved byte-for-byte. The final source/package inputs are
identified separately from earlier exploratory invocations.
