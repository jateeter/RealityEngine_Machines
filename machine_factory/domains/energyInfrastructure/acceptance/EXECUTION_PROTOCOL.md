# Integrated execution evidence and acceptance status

The original cases.json is a dated planning baseline whose receipts remain
unverified. Its NOT_RUN entries and the legacy completion diagnostic's unrunCaseIds
must not be mistaken for a live execution history. Candidate execution records
below report actual software runs separately; only reviewed authentic receipts
through the admission workflow can establish accepted case/domain status.

The accounting runner executes an actual Node storage simulator and reconstructed
meter journal, obtains factors from an actual isolated HTTPS/mTLS provider, and
feeds received factors into the actual Node accounting evaluator. It does not
invoke unit tests as acceptance cases. Hardware/data/provider assertions are
explicitly synthetic; operating control remains DENY. Client and server verify
CA/IP identity and bilateral certificate pins using CI-issued isolated PKI and
existing lane contexts. Simulation timestamps and host acquisition times are
retained separately. This is not a claim of all-conduit AC40 commissioning.

## Predeclared cases and independent oracles

- AC26: one idle interval imports .5 kWh at 400 gCO2e/kWh (200 gCO2e); two idle
  intervals import 1 kWh at 300 (300 gCO2e). Report lower intensity and higher
  absolute emissions, never a reduction claim.
- AC27: change CO2e/CO2, direct/lifecycle, average/marginal, location/market and
  GWP basis in factors received from the provider. Every incompatible splice
  must be rejected without inventing a conversion policy.
- AC29: reconstructed unequal intervals import .75 kWh and separately export
  .25 kWh; weighted emissions are 250 gCO2e and intensity is exactly 1000/3.
  A second actual simulation imports zero and exports .25 kWh. Intensity must
  be null with an explicit zero-denominator reason. Python Fraction arithmetic
  and independent big-endian counter/scale decoding check Node results.
- AC33: provider responses with wrong geography, interval, unauthorized purpose
  or a revision outside the scenario's original authorized fixture revision set
  must be rejected. Do not add a test-wrapper filter to conceal an evaluator
  that accepts the unapproved revision.

All four cases use isolated generic fixtures, pinned source/model/parameter
files and an external private evidence directory. The admitted-domain candidate
and independent admission review remain separate gates. These accounting paths
are not production-provider qualification or physical meter calibration.

## Run and retain evidence

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_integrated_accounting.py \
  --work-dir /absolute/private/new-evidence-directory \
  --ci-root /absolute/RealityEngine_CI --localai-root /absolute/localAIStack
```

The caller creates a new mode-0700 directory outside the source package. The
runner writes every actual input/result, measured transport, provider response
hash, source/build/parameter pins and a 43-case disposition. It never replaces
an existing execution.json. Private keys remain in that external directory and
are not source artifacts. Retain failures without automatically retrying or
changing the independent expected result.

EXECUTED_PASS_PENDING_REVIEW is passing candidate integration evidence, not
independently accepted domain admission. EXECUTED_FAIL is a real mismatch requiring
resolution. BLOCKED_NOT_EXECUTED names missing prerequisites; component tests and
partial native probes do not close those cases. Native/protection peer probes
may be retained as supporting evidence with their explicit case limitations.


## Request-bound rerun

The newer strict evaluator path takes a TEST_ONLY predeclared factor request separately from received provider data. BUILD captures exact event/provider/revision/content bindings before the provider fetch; EVALUATE cannot silently omit that request. Mismatches are refused before aggregation. Legacy offline arithmetic is explicitly marked `factorRequestBound:false`; it is not requested-vintage qualification. Request binding is not a signed authorization or rights approval. The new run in request-bound-execution-results.json supplements and does not erase the initial failure. Future failed executions now yield a nonzero runner exit status.


## AC28 predeclared boundary extension

The held-power two-zone model in assets/boundary-flows.md declares B production intensity 500 and consumption intensity 200 gCO2e/kWh, with a 6 kWh/600 g A-to-B flow and 2,000 g global inventory. Actual mTLS provider acquisition precedes actual Node simulation/accounting. Python exact-value checks are independent of the Node algebra. Imbalance, incompatible basis and unknown-quality provider variants must be refused. This is a synthetic candidate case, not region/physical certification.

## Current diagnostics and supporting voter evidence

`execution-history.json` explicitly indexes candidate records by SHA256 and order. The completion diagnostic validates complete 43-case coverage, allowed execution states, exact counts and nonadmission flags before deriving its current view. `unrunCaseIds` now means latest candidate cases without execution (38), while `planningBaselineNotRunCaseIds` preserves the original 43. Neither field is an admission verdict. Historical failed cases remain visible even when a later run passes. Hash consistency is not authentication of reviewer approval.

`native-voter-execution.json` records source-built C++/Lisp/Scala classifier agreement on 102 cases, validity-gate agreement on 26 cases, and actual signed mTLS worker execution with 22 negative refusals. These are supporting evidence and contribute zero additional complete acceptance passes. Deployed quorum, followers, full-domain regression and authentic admission remain pending.
