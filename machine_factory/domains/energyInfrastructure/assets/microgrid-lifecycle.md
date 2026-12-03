# EI06 generic operating lifecycle

The executable `tools/microgrid_lifecycle.py` and [versioned envelope](generic-lifecycle-envelope.json) implement a bounded TEST_ONLY supervisory state machine. Every required hardware role remains simulated; generic assets are allowed. FSGIM is the integration context, with existing OPC UA DI facets retained. This increment is not a grid/transient solver, relay integration, accepted operating profile or permission to energize equipment.

## States and evidence

| State | Intent and transition evidence |
|---|---|
| DISCONNECTED | Demand OPEN; no energization or black start. Reconnection requires a new request and observed OPEN. |
| SYNCHRONIZING | Demand OPEN while checking permission, grid presence and phase/frequency/voltage differences across a continuous observation dwell. |
| CLOSING | CLOSE is only an intent. Recheck fresh observations, synchronization, permission and close deadline. Only subsequent CLOSED readback establishes CONNECTED. |
| CONNECTED | KEEP_CLOSED for qualified observation; planned island requires reserve, grid-forming readiness and critical-service assertions before requesting OPEN. |
| OPENING | Demand OPEN; CLOSED feedback never establishes ISLANDED. Subsequent OPEN plus island readiness establishes the scenario state. |
| ISLANDED | Demand OPEN; local service/reserve/grid-forming readiness remain required. Grid return never automatically closes the PCC. |
| SAFE_OPEN_PENDING | Demand OPEN after unavailable/untrusted evidence; wait for fresh OPEN readback before DISCONNECTED. |
| TRIPPED | Latched OPEN demand; healthy or stale samples cannot clear it. No model-facing reset exists. |

Unplanned grid loss with CLOSED feedback requests OPEN before island readiness can be accepted. AI and network availability are reported scenario inputs and do not suppress local transition/protection logic. Missing local controller, replay, unknown quality, uncertainty or stale observations instead refuse lifecycle progression. Carbon/model confidence has no override field. Unsupported fields and requests are rejected.

Black start is explicitly **unsupported** in this version. The absence of that capability is not an AC04 pass. Critical-service values and grid-forming readiness are synthetic scenario assertions here, not proof of physical power balance or duration. The protection input is not cryptographically qualified; existing signed sensors and durable relay still need a deliberate integration with the lifecycle and a compatible island electrical model.

## Parameter provenance and numerical scope

Voltage/frequency, capacity/reserve and critical-demand limits are read from the exact SHA-bound existing generic protection profile. Additional sample age, gap, uncertainty, synchronization dwell/deltas and close timeout parameters each carry units in the envelope. All are explicit generic scenario assumptions with PENDING review and no named reviewer. They are not represented as universal IEEE/IEC/NIST requirements.

The model uses exact decimal comparison for electrical values and integer milliseconds. It requires strictly advancing evaluation time, observation time and sequence; synchronization gaps restart the dwell. Delayed close feedback cannot bypass expired intent or withdrawn permission. There is no differential/network solver, phase transient, load-shedding optimizer, thermal/hazard model, fuel/endurance model or device-clock qualification. Those omissions prevent complete operating acceptance.

## Hazard/control/oracle coverage

| Hazard | Executable control | Independent expected assertion in focused tests |
|---|---|---|
| Premature reconnection | Continuous sync dwell and subsequent close feedback | No CONNECTED state on CLOSE intent alone |
| Permission lost or delayed close | Recheck conditions and bounded intent lifetime | OPEN; no CONNECTED on delayed CLOSED sample |
| Wrong phase/frequency/voltage delta | Reject close while any threshold fails | Each bad condition blocks CLOSE through repeated samples |
| Grid loss with closed PCC | OPENING before island state | OPEN requested, no ISLANDED before OPEN feedback |
| Missing critical load or reserve | Refuse planned island/readiness | No island state; loss of island service leaves it |
| AI/network outage | Local transition logic remains callable | Grid-loss opening and island observation progress without either service |
| Stale/replayed/unknown sensing | SAFE_OPEN_PENDING and reset synchronization | No close or service-ready claim from untrusted observation |
| Local electrical fault | Latched TRIPPED | Healthy/replayed samples and reconnect requests cannot reset it |
| Unsupported black start | Explicit capability refusal | No energization/close intent from disconnected state |

Run `python3 -m unittest discover -s machine_factory/domains/energyInfrastructure/tools -p test_microgrid_lifecycle.py` from the repository root. Twelve focused software tests pass. These checks do not stand in for integrated acceptance or independent engineering review. The next integration must supply simulated PCC operation/readback, qualified signed sensing, the independent relay and island power/service oracles before claiming complete case execution.
