# AC01 R02 response and settling assessment

Status: technical recommendation only; independent disposition pending. R01 owner acceptance remains limited to its nominal scope and open C01–C05 conditions. This assessment changes no runtime profile or acceptance status.

The independent rational worksheet verifies all 16 review source pins before calculating the declared response. It imports no production response functions. Reproduce with `python3 tools/review_ac01_r02.py`; the committed assessment records the worksheet and input-pin hashes.

For the five scheduled transitions, first sampled entry into the 50 W settling band occurs at 0, 3500, 3500, 1500 and 3500 ms. The minimum sampled margin against the 4000 ms deadline is 500 ms. A 3 kW transition enters the continuous band at 3450 ms and reaches its exact target at 3500 ms. Sampling every 250 ms and monotonic target hold explain the distinction. Zero change is settled initially.

The declared model has no overshoot or oscillation by construction. Its monotonicity supports between-sample reasoning for this model only. The 500 ms response delay, 1000 W/s slew and 50 W band are generic assumptions, without manufacturer or standards-based performance attribution. Logical simulation time does not establish wall-clock command latency, physical response, authorization-lease validity or durability timing.

Numerical precision must remain separate from measurement uncertainty: the 1e-9 kWh oracle tolerance is 0.0036 J; the native 0.01 Wh counter quantum is 36 J (10,000 times larger). Stored-energy projection at 1e-6 kWh is 3.6 J. The 1e-6 W oracle comparison tolerance does not specify instrument accuracy. R03/R04 must address electrical fidelity and measurement uncertainty independently.

Counterfactual worksheet tests illustrate semantics, not native execution: increasing delay to 1051 ms makes the first sampled band entry 4250 ms, beyond the deadline. A slower 850 W/s ramp enters the band before 4000 ms and is sampled there at 4000 ms, even though exact target arrival is later; the stated settling requirement concerns the band, not exact arrival. These do not prove native rejection behavior.

Recommendation: accept R02 only for the pinned nominal simulation, subject to these conditions:

- R02-C01: retain the exact model and nominal scope; any changed response assumptions require a new assessment and applicable execution evidence.
- R02-C02: preserve the distinction between simulated time, native wall-clock lifecycle and physical response; do not label generic values as certified equipment performance.
- R02-C03: retain band-based settling and independent numerical versus metrology tolerances; route electrical and uncertainty approval to R03/R04.
- R02-C04: require the remaining engineering reviews and a fresh complete-case execution before AC01 acceptance; this worksheet supplies neither operational authority nor a signed certificate.

No independent R02 disposition is recorded. The next review is R03 electrical-model fidelity; native timing fault/refusal evidence and complete-case execution remain separate acceptance work.
