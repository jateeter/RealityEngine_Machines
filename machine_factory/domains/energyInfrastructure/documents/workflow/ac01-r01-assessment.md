# R01 technical assessment: scenario and operating envelope

**Technical assessment completed; the owner accepted the exact nominal scope
with C01–C05 on 7 December 2026. No signed certification was issued.** This
worksheet is automated arithmetic review, not a signature by the appointed
certifier or a claim of reviewer independence. No private signing key was read.

Recommendation for the independent reviewer: **ACCEPT_FOR_DECLARED_SCOPE only
with the conditions below**, limited to the fixed nominal simulation reference.
This does not approve a robust operating envelope, physical plant, other AC01
criteria or domain admission. The formal decision record now captures that explicit conditional owner acceptance;
conditions remain open and engineering competence has not been attested by this
chat response.

## Method and nominal results

[The reproducible worksheet](../../tools/review_ac01_r01.py) uses Python rational
arithmetic and does not import the production ramp simulator or its oracle.
It verifies the 16 source hashes already pinned by the review request. For each
900-second interval it independently integrates the previous setpoint, 0.5-second
delay, 1 kW/s linear slew and final hold. Segments split at storage-power zero;
charging/discharging efficiencies are applied separately. Energy extrema are
checked at every monotone-segment endpoint, not just command endpoints.

This worksheet checks storage energy and **algebraic steady PCC balance**. It
does not reproduce the RC transient/capacitor contribution to PCC power and does
not qualify R02 response or R03 electrical fidelity. The coupled electrical
oracle remains separate.

| Quantity | Result | Declared limit / margin |
| --- | --- | --- |
| Storage targets | −4, −1, +2, +3, 0 kW | All within ±4 kW; first target equals charge ceiling |
| Absolute target changes | 0, 3, 3, 1, 3 kW | All within 3 kW; three changes equal the step ceiling |
| Nominal steady PCC targets | 6, 3, 0, −1, 2 kW | Within −2 to +6 kW; **zero import headroom**, 1 kW export headroom |
| Minimum / closing stored energy | **3.16425 kWh** | Reserve 3 kWh; margin **0.16425 kWh (164.25 Wh)** |
| Maximum stored energy | **4.72675 kWh** | Capacity 10 kWh; margin **5.27325 kWh** |
| Energy conservation | Exact rational equality | Opening + charging after losses − discharge inventory withdrawal |

The calculated closing energy equals 12657/4000 kWh. It agrees with the retained
coupled run's exact storage state 22782600000/7200000000 at
`independentProtection.modeledElectricalTrip.observation.exactDynamicState.storedEnergyKWh`.
The retained report hash is
`f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53`.
The preparer inspected those bytes; this comparison is not a fresh native run or
independent certification of the report's origin.

## Boundaries exposed by the assessment

1. **The nominal case sits exactly on the import and charge ceilings.** An
   illustrative +100 W net-load perturbation at the initial charging point gives
   6.1 kW algebraic PCC import, above the declared 6 kW ceiling. No robustness
   margin can be inferred from the nominal pass.
2. **Reserve compliance depends on the declared efficiency.** Keeping the same
   schedule but illustrating discharge efficiency 0.72 instead of 0.8 yields
   approximately 2.990638889 kWh closing energy, below reserve. This is an
   arithmetic sensitivity example, not a native test, an asserted equipment
   tolerance or an approved alternate profile.
3. The targets, initial state, efficiencies, fixed load/PV, interval duration and
   capacity/reserve are generic, hash-pinned simulation assumptions. They are
   not established manufacturer ratings, normative tolerances or an uncertainty
   distribution. Review of their adequacy for the selected reference scope is
   still required.
4. Existing storage screening already checks power/step, initial energy,
   projected reserve/capacity and import/export limits. This review does not
   claim those checks are absent. Their actual evidence must be joined to the
   selected complete-case path; nominal arithmetic alone cannot establish
   detection/denial under disturbed or changed inputs.

The sensitivity calculations assume the changed schedule is executed unchanged;
the existing feasibility gates could reject it instead. They do not demonstrate
an observed native limit violation or a failure of those gates. Zero nominal
headroom is an explicit boundary condition for review, not automatically a defect.

## Conditions for the proposed scoped acceptance

- **C01 — Exact nominal scope:** limit acceptance to the pinned five utility
  requests, initial energy 3.6 kWh, fixed 3 kW load / 1 kW PV, fixed efficiencies,
  900-second intervals and declared initial grid-connected condition. Do not
  present this as approval of load/PV variation, uncertainty or field deployment.
- **C02 — Boundary evidence:** identify the existing or additional actual
  complete-path checks for charge/discharge/step/import/export/reserve/capacity
  boundaries, changed inputs and timing. Inputs outside the reviewed scope must
  refuse or follow a separately reviewed derating policy; do not assume one exists.
- **C03 — Zero-margin decision:** the independent reviewer must explicitly accept
  zero nominal import/charge margin for this limited reference, or prescribe a
  revised schedule/envelope and rerun. Do not quietly enlarge the 6 kW limit.
- **C04 — Reserve assumption:** independently accept the generic sizing and
  fixed efficiencies for nominal simulation, or specify uncertainty/efficiency
  ranges and additional test cases before accepting broader behavior.
- **C05 — Separate gates:** R02–R08, fresh complete-case execution, required
  specialist capability certification and authentic admission remain separate.
  No operation becomes authorized from this recommendation.

[The machine-readable assessment](../../acceptance/ac01-r01-technical-assessment.json)
retains exact fractions and illustrative sensitivities. Five worksheet tests
cover nominal values, no-authority behavior, source drift, contradictory interval
basis and an out-of-envelope proposal. These are analytical tests, not complete
native AC01 case results.

The owner response “Accept nominal scope with C01–C05” is retained in
[the decision record](../../acceptance/ac01-engineering-review.json), attributed
to the appointed certifier identity. This is conditional scope acceptance, not a
cryptographically signed certificate or an attestation of engineering competence.
The worksheet retains its own no-approval result; consult the separate decision
record for the later owner disposition. Conditions C01–C05 and R02–R08 remain
open. This assistant has not signed or issued a certificate.
