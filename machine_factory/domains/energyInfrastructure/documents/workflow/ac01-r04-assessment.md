# AC01 R04 metering boundary, quantization and energy uncertainty

Status: technical recommendation only; independent disposition pending. This review preserves R01's conditional nominal scope and leaves R02/R03 dispositions unchanged. It changes no runtime profile, permission or complete-case acceptance.

## Boundary and quantities

The facility-side PCC meters integrate directional real power separately: imported energy is the integral of max(Ppcc,0), exported energy the integral of max(−Ppcc,0). Their difference is net energy; netting before directional integration would erase simultaneous interval import/export history. The upstream grid quantity also includes feeder dissipation, which is reported separately and must not be silently mixed into PCC or storage ledgers. Capacitor energy change belongs in the facility balance. Exact fractional storage state, numerical network integrals and encoded meter counters remain distinct quantities.

The pinned SunSpec model 203 subset describes unsigned 32-bit cumulative Wh counters in big-endian order, with a separate signed scale exponent. This fixture uses −2, so one count equals 0.01 Wh = 0.00001 kWh = 36 J. This is a fixture representation choice, not a claim that every SunSpec meter uses that resolution. The opening nonzero counters are baselines; compare endpoint differences within the same source identity, scale and counter epoch.

The existing decoder and interval evaluator explicitly handle missing values and scale, invalid quality, stale interval end, identity/epoch changes and decreasing counters. They do not guess rollover/reset correction. All-ones acc32 is a valid value; zero is treated as not accumulated by the pinned profile. The simulator refuses overflow instead of wrapping. These reviewed source behaviors are not a fresh successful execution of the JavaScript test suite.

## Quantization audit

The new worksheet independently applies rational ideal-floor arithmetic to the existing Python electrical oracle's nominal cumulative energies. It is not another electrical solver or an actual wire capture. It verifies the review source pins and records additional metering-source hashes.

For cumulative quantity E, ideal encoding is floor(E/q) with q=0.01 Wh. A cumulative reading understates by less than q. An interval difference has signed error r_start−r_end, where each retained residue lies in [0,q); therefore its absolute error is less than q, not necessarily an understatement. For independently quantized directional import/export, net interval error is less than 2q. No relative precision guarantee follows for tiny or near-zero intervals.

Across adjacent intervals in one unchanged epoch, endpoint differences telescope. Do not multiply a full-horizon bound by five merely because five intervals are reported. The nominal ideal-floor import total is 2.75196 kWh versus oracle 2.7519667368488956 kWh, an error of −0.006736849 Wh. Export is 0.24999 kWh versus 0.24999994444758109 kWh, an error of −0.009944448 Wh. Both retain residue and remain within acc32 capacity.

The actual coupled encoder rounds to six decimal raw-count places before flooring to remove numerical near-integer noise. Under ideal nearest-rounding arithmetic this adds at most 0.0000005 raw count per endpoint: conservative directional interval and net bounds become q×1.000001 and 2q×1.000001. Those are quantizer-only bounds, excluding binary floating-point evaluation error. This worksheet intentionally audits ideal floors and does not assert bit-exact parity with that implementation at every rounding boundary. Existing raw-register oracle checks remain necessary.

## Uncertainty and carbon limits

Quantization is only one component of uncertainty. A physical budget also needs instrument calibration/accuracy, CT/PT scaling and phase error, sampling/integration response, clock alignment, missing data, meter placement, counter epoch continuity and uncertainty correlations. These are not supplied for physical assets. R03's numerical energy tolerance of 0.05 J (0.000013889 Wh) is much smaller than the 36 J quantum; it is a solver comparison threshold, not device accuracy. Exact storage arithmetic removes arithmetic rounding, not uncertainty in efficiencies, initial state or physical behavior.

Electricity carbon intensity cannot be derived from the PCC counters alone. Qualified factors need units, geography, time coverage, provenance, accounting method and a matching system boundary. Import emissions, export attribution and storage-carried carbon need explicit policy; do not award avoided-emissions credits or infer a carbon-performance improvement from this synthetic run. Zero or negative net energy makes naive net-energy intensity especially unsuitable. The existing interval evaluator correctly returns carbonIntensity=null without an emissions factor.

## Recommendation and conditions

Recommend accepting R04 only for the pinned synthetic accounting representation, subject to independent approval:

- R04-C01: retain facility-side PCC directional energy; disclose feeder loss, capacitor balance and storage quantities separately.
- R04-C02: retain cumulative residue, same-epoch endpoint differences and explicit refusal of discontinuity/overflow. Preserve quantization bounds and near-zero limitations.
- R04-C03: do not present quantization or numerical tolerances as a complete physical uncertainty budget. Require instrument and timing evidence for any physical measurement claim.
- R04-C04: keep carbon intensity uncomputed until qualified factors and boundary/time/location/accounting policies are reviewed; prohibit unsupported carbon reduction claims.
- R04-C05: rerun JavaScript meter and durable raw-readback regressions with repository dependencies available, then supply remaining reviews and fresh complete-case evidence before AC01 acceptance.

Validation: 17 R01–R04 worksheet tests pass. The JavaScript meter test module was attempted but failed before test execution because this isolated worktree lacks the existing ajv dependency; no installation was performed. Reproduce the audit with `python3 tools/review_ac01_r04.py` and the worksheet tests with `python3 -m unittest discover -s tools -p 'test_review_ac01_r0*.py'` from the domain folder. This is neither independent approval nor a signed certificate.

## Dependency recovery and fresh local validation

Following explicit owner authorization, repository lockfile dependencies were installed in the R01–R04 isolated worktrees using `npm ci --ignore-scripts --no-audit --no-fund`. All resolve ajv 8.20.0 and ajv-formats 3.0.1; no tracked dependency files or global configuration changed. The initial missing-ajv failure above is historical and is now resolved locally.

On the R04 branch, all 50 JavaScript meter tests and all four durable electrical tests now pass. The electrical suite exercises signed protected transactions, durable reopen and the 1435-check electrical oracle, frequency-triggered isolation, stuck PCC versus independent series contact, and tampered meter/isolation rejection. The suite took 288.585 seconds. These are local component/integration regressions, not a fresh complete native AC01 acceptance run. R04-C05's local dependency/test portion is satisfied; the remaining reviews and complete-case evidence remain outstanding.
