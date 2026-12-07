# AC01 R05 protection, contact independence and service continuity

Status: technical recommendation only; independent disposition pending. This assessment preserves R01's accepted nominal scope and open C01–C05. It changes no protection settings, runtime authority, certificate or complete-case result.

## Frequency stimulus and trip timing

The connected final nominal state is 239.331471 V phase RMS with storage at zero. A declared grid-frequency step from 60 to 61 Hz passes through a first-order tracker with a 50 ms time constant. The tracker reaches the inclusive 60.5 Hz protection boundary at 34.657359 ms and exceeds it thereafter; after the modeled 100 ms stimulus it reads 60.864664717 Hz. The fixture evaluates the relay from that end-of-stimulus observation; it does not demonstrate continuous relay detection at the analytical crossing instant.

The series contact opens 5 ms after the trip model starts, and the normal PCC pole opens after 100 ms. Those delays are relative to the trip invocation, not the original frequency disturbance. The sequence also includes sample acquisition, signed handoff, relay evaluation and journal/actuation work. No measured or certified end-to-end wall-clock trip bound follows from adding these simulation delays. The generic 59.5–60.5 Hz and 207–253 V limits are project assumptions, not settings attributed to a grid code or manufacturer.

## Durable latch and independent-contact assumption

Fresh tests confirm that a detected fault latches the durable simulated relay OPEN, survives restart and abrupt process exit, and cannot be cleared by a later healthy sample. Binding/source drift, corrupt state and clock rollback refuse or hold; an invalid discretionary command does not discard a detected electrical fault. UNKNOWN/stale samples hold without inventing numerical predictions. A healthy simulated CLOSED state remains controlAction=DENY and confers no physical permission. There is no reset/reclose API qualified by this review.

The generic standalone breaker asset starts OPEN, whereas the coupled AC01 reference and durable relay fixture deliberately start connected/CLOSED. These are distinct fixture initialization contexts, not an energization or reconnection procedure. Approval of the connected scenario does not qualify close synchronization or startup.

The electrical model distinguishes mechanical PCC position from effective isolation: at 5 ms, a healthy series contact is OPEN while the PCC pole is still CLOSED. When the pole is stuck CLOSED, series opening still yields zero modeled PCC power. This verifies the declared logical/electrical behavior, not physical independence of supplies, wiring, sensing, contacts or common-cause failure resistance. There is no validated reliability or selectivity analysis.

A fresh counterfactual component test delays series opening beyond the one-second observation window while the PCC pole is stuck. Effective isolation remains CLOSED. That sensitivity is not an implemented dual-contact fault mode or complete-path fault qualification. It shows why the output's `independentSeriesIsolation=true` field must be read as a model assumption, never as isolation proof; actual positions, effectiveIsolation and PCC power are the evidence. A separate series-contact failure model and common-cause qualification would be required to widen scope.

## Service budget and loss

On isolation, grid-following DER/storage contribution is disabled and frequency is UNKNOWN, not zero or nominal. The remaining capacitor supplies the full 3 kW load until the declared 200 V cutoff. This cutoff differs from the relay's 207 V lower operating threshold; their coordination is not physically qualified. The model does not claim grid forming, a stable island, black start, or preferential shedding of the 1 kW noncritical load.

Starting from the pinned final equilibrium, available capacitor energy down to 200 V is 2159.944134 J. An independent analytical budget gives 719.981378 ms of post-isolation full-load support: continuous cutoff at 724.981378 ms after trip invocation. The simulator's 1 ms stepping releases the load at 725 ms. At the one-second observation end, unserved energy is **0.229166667 Wh across the total 3 kW load**. The corresponding 2 kW critical-load share is **0.152777778 Wh**, calculated from the fixed load ratio; the existing unservedEnergyWh field is total load, not critical-only.

The final crossing step grants a full millisecond of service and clamps capacitor energy at cutoff. Its worst-case service-energy discretization is at most 3 J (0.000833333 Wh); this service-event approximation is separate from R03's connected smooth-solver comparison tolerance. After release the residual voltage decays through a generic 1 kohm bleeder; it is not proof of safe touch voltage or physical de-energization.

For the fixed final zero-storage operating point, the 5 ms pre-isolation segment holds starting voltage and uses its corresponding grid power; it does not solve a new transient during that segment. Wider starting states, different DER shutdown trajectories, contact bounce and multiple faults require a revised model and convergence/event tests.

## Evidence and validation

The new analytical worksheet imports no production solver. All 19 R01–R05 worksheet tests pass, as do five new JavaScript component tests, nine independent-relay tests and nine durable-relay tests (42 total). These direct R05 tests require no ajv installation in the new R05 worktree. The unchanged durable electrical path also has the previously recorded four passing tests in each of the dependency-restored R03/R04 worktrees; those results are not relabeled as new R05 execution.

The retained partial native report was read-only hash verified as f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53. It records a latched FREQUENCY_OUT_OF_RANGE trip, zero final PCC power, OPEN contacts, UNKNOWN frequency, zero critical load served and 0.229166667 Wh total unserved energy. Its completeCaseExecuted remains false. No runtime database, private key or full credential-bearing request capture was copied into this review.

Reproduce from the domain directory with `python3 tools/review_ac01_r05.py`, `python3 -m unittest discover -s tools -p 'test_review_ac01_r0*.py'`, `node --test tools/test_review_ac01_r05.mjs`, and the Python test modules `test_independent_protection.py` and `test_durable_protection.py` via unittest discovery. Worksheet/input hashes and additional source hashes are recorded in the JSON assessment.

## Recommendation and conditions

Recommend accepting R05 only as a fixed nominal simulation of protection workflow and measured service loss, subject to independent approval:

- R05-C01: retain the assumed healthy separately opening series contact; qualify neither physical independence nor common-cause/double-contact failure resistance. Treat the independence flag as an assumption and actual isolation readback as evidence.
- R05-C02: retain declared simulation delays separately from detection and wall-clock latency; require measured end-to-end evidence and settings/coordination review before any physical protection claim.
- R05-C03: explicitly accept loss of both critical and other load, the total-versus-critical energy distinction, and the 1 ms/3 J service approximation. Prohibit continuity, stable-island and grid-forming claims.
- R05-C04: preserve durable trip latching, fail-closed/HOLD behavior, UNKNOWN island frequency and the separation of connected fixture initialization from energization/reclose authority.
- R05-C05: restrict acceptance to the pinned single-frequency-stimulus/final-operating-point simulation. Require R06 lifecycle/recovery review, remaining reviews and fresh complete-case evidence; additional starting states, contact faults or service requirements require new qualification.

No independent R05 decision or signed certificate is issued. The next review is R06 Source/action/utility lifecycle and recovery scope.
