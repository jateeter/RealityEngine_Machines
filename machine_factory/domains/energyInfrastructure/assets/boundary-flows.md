# AC28 distinct production and consumption boundaries

The versioned `two-zone-boundary-scenario.json` and `tools/evaluate_boundary_flows.mjs` implement an exact synthetic one-hour held-power model. A produces 10 kWh, consumes 4 and exports 6 to B. B produces 2 kWh and consumes 8, importing 6. Synthetic compatible direct CO2e factors are 100 g/kWh in A and 500 in B. These are explicit generic scenario parameters pending review, not regional data or normative emission factors.

The accounting oracle is predeclared: A production/consumption intensities are 100/100; B production intensity is 500 while consumption intensity is `(2*500 + 6*100)/8 = 200` gCO2e/kWh. The transferred 6 kWh carries 600 g from A. Global production and consumption emissions both total 2,000 g; transfer emissions are lineage, not an additional emissions inventory. B's local production and imported/consumed energy never share a misleading series label. Zero generation or consumption leaves its corresponding intensity undefined.

The model is a bounded directed two-zone algebraic energy balance, not an AC load-flow or dynamic grid solver. Powers are held for exactly one hour. It supports no storage, losses, other flows, reverse transfer, arbitrary topology or offset credit; these require a different explicit model. Simulated generation, load and intertie readback are derived using exact rational arithmetic. FSGIM Generator/Meter/Load are project integration roles, not asserted normative property equivalence; existing OPC UA DI source facets are not altered.

The integrated accounting runner obtains the scenario through an actual isolated pinned-mTLS synthetic provider and invokes the actual Node model/evaluator. The Python oracle independently checks both zones, separate series, directed flow lineage and conservation. Imbalanced flow, incompatible basis and unknown-quality provider variants must be rejected. Fourteen focused software tests cover those paths plus rights, stale data, topology, nonfinite/negative values, unsupported storage/loss and zero denominators. All required hardware is simulated; no physical meter certification or real provider qualification is claimed.

This extends the candidate AC28 execution path. Exact-source execution evidence must be recorded separately after running. Independent review/admission remains pending, controlAction remains DENY, and the model cannot authorize dispatch or carbon credits. Larger regional production/consumption accounting, endogenous mix, loss allocation, storage and lifecycle factors remain outside this explicit scenario.


## Actual execution

At exact source `67e643ebe52db1d4298fdcd38371626dcb9954f2`, the actual mTLS provider/Node model run passed the predeclared AC28 positive and three negative variants. AC26/27/29/33 also passed in the same fresh run. [Execution record](../acceptance/boundary-execution-results.json) reports 5 candidate passes, no failures and 38 blocked. Fourteen focused boundary tests passed; independent admission remains pending.
