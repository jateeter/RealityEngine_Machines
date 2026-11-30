# Independent steady-state observation screen

The [screen](../tools/screen_observation_oracle.py) runs after source-bound BEDES
decoding and detached simulator-signature validation, before the durable inbox
commits a signed observation's consumption and evidence. It evaluates a separate
[scenario profile](independent-observation-oracle.json), reproduced by the
[builder](../tools/build_observation_oracle.py) and checked by package verification.
Signer-provided metadata cannot override or replace it.

| Selected synthetic fixture point | Inclusive expected range |
| --- | --- |
| Total AC current | 12–13 A |
| Average active-phase line-neutral voltage | 228–232 V |
| Average active-phase line-line voltage | 397–403 V |
| Frequency | 59.9–60.1 Hz |

These are independently authored expectations for the existing steady-state test
fixture. They are not normative IEEE/IEC requirements, protection thresholds,
engineering-approved envelopes or general microgrid operating limits. Other
states, including legitimate outage or island transitions, need their own
reviewed scenario contracts; the signer cannot select a more permissive mode.
The two voltage references remain separate. No phase balance, square-root
conversion, active-phase availability or electrical topology is inferred.

## Disposition and evidence

The screen checks the PCC Meter, FSGIM function projection, accounting boundary,
electrical binding digest and each point's name, aspect and unit. In the inbox it
receives the already schema-validated output of the strict BEDES decoder; it is
not a replacement standalone validator for arbitrary observation objects.
Decimal strings are compared exactly, without binary floating-point rounding.
Profile/source drift or invalid context fails before consumption commits.

A range failure sets that point's usable value to null, marks it ineligible and
adds OUTSIDE_SYNTHETIC_SCENARIO_RANGE. Raw value/scale and the signer's original
GOOD quality assertion remain visible. Other eligible points retain their own
results, but aggregate allDataEligible becomes false. Previously ineligible or
unknown data is never promoted. The separate plausibility report names the
profile digest, scenario and failed point; a valid signed held sample consumes
its sequence and retains that report with the signed evidence. A screen failure
rolls back both evidence and the consumption watermark.

The profile and screen/builder source hashes join the accepted inbox
configuration fingerprint. Existing stores are not automatically migrated when
these pins change. Storage consistency and replay guarantees remain local and
assume a trusted owner; privileged rewriting/rollback is not prevented.

## Observed adversarial probe

The [explicit live probe](../tools/run_observation_oracle_probe.py) used disposable
CA material and actual TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768 SunSpec
polls. The normal fixture passed. A second read returned raw PhV=10000 with
V_SF=-1, or 1,000 V line-neutral. Its detached signature, sequence, clock and GOOD
quality statement were valid. The independent screen held that voltage, nulled
its usable value and left the evidence signed/GOOD for diagnosis. The retained
state reopened with both observations consumed, without a native Source write.

The targeted tests also check inclusive boundaries and tiny out-of-range values,
profile relaxation, context/voltage-reference substitution, bad decimal input,
unknown-quality holds and atomic failure. A dedicated test confirms that a false
231 V value remains inside the selected range. Passing this screen therefore
means only within-fixture-range plausibility, not physical truth.

## Remaining scope and reproduction

This is a narrow component test, not the integrated false-but-authenticated
DER/SOC acceptance case. Temporal/slew/cross-sensor consistency, redundant
measurement/model-state comparison, sensor uncertainty, DER/SOC oracles, dynamic
scenario selection, incident latches and recovery qualification remain pending.
A later in-range reading can pass the range screen; it does not clear an incident
or authorize reconnection. Control remains DENY and physicalTruthVerified false.
No native Source or runtime DI nodes are created. All 43 integrated cases remain
NOT_RUN and domain admission remains unperformed.

From the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_observation_oracle.py
python3 -m unittest discover \
  -s machine_factory/domains/energyInfrastructure/tools -p test_observation_oracle.py
python3 machine_factory/domains/energyInfrastructure/tools/run_observation_oracle_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack
```

The existing test-only mTLS link is reused. Detached statements remain out-of-band
project simulation evidence. No network route, installed trust, running service
or production attestation interface is changed.
