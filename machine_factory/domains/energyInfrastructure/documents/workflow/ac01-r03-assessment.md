# AC01 R03 electrical fidelity and numerical-oracle review

Status: technical recommendation only; independent disposition pending. R01's nominal-scope acceptance and open C01–C05 remain unchanged; R02 is separately pending. No parameter, runtime permission or complete-case status changes here.

## Model and boundary

The connected model is a balanced three-phase RMS envelope: phase-grid voltage 240 V, feeder resistance 0.24 ohm per phase, and equivalent bus capacitance 0.25 F. With r = Rphase/3, facility PCC power is V(Vg−V)/r and feeder loss is (Vg−V)^2/r. Capacitor energy E = CV²/2 follows dE/dt = Ppcc + Pstorage + Ppv − Pload. These equations conserve energy at the declared facility boundary; upstream supply includes the separately reported feeder loss. R04 must approve metering and carbon attribution.

The stable high-voltage equilibrium is (Vg + sqrt(Vg²−4rD))/2 for net demand D. The five nominal equilibria span 237.98305–240.33287 V. Their local linear time constants are approximately 19.972–20.171 ms. The generic collapse boundary is 180 kW at these fixed parameters; this algebraic boundary is not an equipment rating or an approved operating envelope. The nominal 6 kW maximum demand remains R01's boundary.

Initial operation assumes an already connected stable equilibrium; startup, black start and reconnection synchronization are not qualified. Balanced RMS behavior omits unbalance, reactive power, harmonics, switching, arcs and inverter controls. Equivalent capacitance is a declared envelope parameter without an identified physical equipment derivation. A nominal frequency tracker is not a validated frequency-control or grid-forming model. No physical fidelity or standards conformance follows from numerical agreement.

## Numerical checks

The JavaScript simulator integrates voltage with RK4 at 1 ms, directional energy with sampled quadrature, and explicitly splits import/export crossings. The existing Python oracle integrates capacitor energy at 2 ms with RK-stage quadrature. Different state variables and quadrature reduce implementation coupling; both share the model equations and generic assumptions.

The new independent worksheet imports neither production solver. It repeats connected nominal energy-state integration at 4, 2 and 1 ms, checks common sample voltages, cumulative import/export/loss integrals, energy conservation, and convergence before the analytical 895-second hold. All checks pass. Maximum refinement differences are approximately 3.33e-12 V and 1.98e-7 J, below declared 2e-5 V and 0.05 J comparison tolerances. These are numerical consistency results, not rigorous global error bounds; floating-point roundoff is visible at this scale. Smooth nominal convergence does not establish convergence around protection discontinuities.

A fresh direct execution of the JavaScript network against the existing Python oracle compared all 110 observation points: maximum voltage difference 4.55e-13 V and maximum import/export/feeder-loss difference 8.36e-5 J. This was a local solver comparison, not a new native integrated AC01 run. The retained historical partial run independently reports 1435 electrical checks passing, parameter review PENDING, and completeCaseExecuted=false.

The four broader durable electrical tests were attempted but failed during setup: Node could not resolve the existing `ajv` dependency in this isolated worktree. No simulator assertion was reached and no new installation was performed. This gap remains explicit; it does not invalidate the direct solver comparison or replace durable-path execution evidence.

## Recommendation and acceptance conditions

Recommend accepting R03 solely as a reduced connected nominal simulation, subject to independent approval and these conditions:

- R03-C01: approve the declared generic equivalent model for software workflow verification only; do not claim equipment performance, physical grid qualification or standards certification.
- R03-C02: retain initial stable connection, balanced operation, fixed demand/PV and R01's nominal bounds. Changed parameters or topology require renewed numerical and engineering review.
- R03-C03: preserve the facility/upstream boundary and numerical-versus-metrology distinction. R04 must approve counter quantization, measurement uncertainty and carbon attribution.
- R03-C04: treat protection discontinuities, loss of grid, contact independence and service continuity as R05 work; require fresh complete-path evidence and remaining reviews before AC01 acceptance.
- R03-C05: run durable electrical regression with the repository's existing dependencies available; do not substitute this convergence worksheet for the blocked tests or a complete-case run.

Reproduce the convergence assessment with `python3 tools/review_ac01_r03.py` and run `python3 -m unittest discover -s tools -p 'test_review_ac01_r0*.py'` from the domain directory. Source pins and worksheet hashes are recorded in the committed JSON. No independent approval, certificate or operating authority is issued by this assessment.
