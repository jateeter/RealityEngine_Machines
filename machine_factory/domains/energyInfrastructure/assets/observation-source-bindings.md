# Inactive native Source binding drafts

The [producer](../tools/draft_observation_sources.py) now converts internally
verified and independently screened simulation observations into concrete native
Source-create bodies. The [reproducible binding profile](observation-source-bindings.json)
uses the first extension block after the 187 seed-disposition blocks:

- proposed candidate machine: ENI_EXT_ObservationQualification, authored only in the factory;
- proposed block: [97984, 98048), within the existing EI02 factory plan;
- input region: [97984, 98016), length 32;
- 17 declared predicate cells, with 15 reserved zero cells having no Source writer.

This is a factory plan, not an active reservation or domain admission. The
[builder](../tools/build_observation_sources.py) rechecks declared corpus/service
and other factory-candidate windows, code-prefix/identity collisions, plan bounds,
and current domain declarations before producing a draft. An already-declared
domain or an unrecognized/modified candidate requires a reviewed contract transition.
It does not inspect live runtime Source IDs, active writers or vector capacity.

## Predicate layout

| Relative cells | Meaning |
| --- | --- |
| 0–2 | A: UNKNOWN, HOLD, ELIGIBLE |
| 3–5 | PhV line-neutral: UNKNOWN, HOLD, ELIGIBLE |
| 6–8 | PPV line-line: UNKNOWN, HOLD, ELIGIBLE |
| 9–11 | Hz: UNKNOWN, HOLD, ELIGIBLE |
| 12–14 | aggregate: UNKNOWN, HOLD, ELIGIBLE |
| 15–16 | simulator signature: UNVERIFIED, VERIFIED |
| 17–31 | zero; no proposed writer |

Each group is one-hot. Missing/unqualified source quality or missing native point
metadata maps to UNKNOWN. Other held observations, including independent range
failures and expiry, map to HOLD. Aggregate is UNKNOWN if any point is UNKNOWN,
otherwise HOLD if any point is held, otherwise ELIGIBLE. These are data-eligibility
predicates, not grid-health, physical-truth or operating-authority predicates.
A verified signature never overrides quality or independent screening.

## Native shape and activation boundary

Each predicate has a stable domain-scoped Source ID and a single-cell region.
The existing POST /api/sources shape is used: type simulated, pattern constant,
frequency 1, amplitude 0, dcOffset equal to the projected bit, active false.
Source kinds version 2 classifies simulated input under its measured/synthetic
surface; no invented sensor provider, test-source identity or origin is supplied.
The reviewed taxonomy digest is included in the profile.

The Source-body snapshots have **no TTL** and do not implement an atomic live
multi-cell update. Activating them would freeze their values; this producer has
no registration, activation, PATCH, sensor-ingress or vector-write function.
They must remain inactive until allocation, candidate runtime behavior, writer ownership,
expiry/freshness behavior and atomic ingress are accepted and tested. They cannot
stand in for continuous telemetry. The output explicitly sets activationAllowed,
reservationActive and nativeSourceWritten false, with snapshotOnlyNoTTL true.

Draft generation runs inside the inbox's pre-commit path. Binding/collision or
scope failure rolls back evidence and consumption. Signed receipts retain the
draft with their independent-screen decision. The producer consumes the trusted
in-process decoder/verifier output; it is not an authentication endpoint for
caller-supplied JSON claiming verified status. Public fields and stored hashes
remain consistency evidence under a trusted local owner, not rollback defense.

## Verification

The C++, Lisp, Scala and Manager Source-create implementations were inspected
against the authoritative SURFACE_SPEC create-body contract. The local probe
performed actual mTLS SunSpec polling and signature/range checks, then passed
both normal and correctly-signed false-voltage drafts through Manager's actual
TypeScript normalizeCreateBody function. All 34 bodies were preserved with
active false. No HTTP request or native runtime registration was performed.
C++/Lisp/Scala runtime parsing, native-region capacity, concurrent writer behavior,
TTL/expiry, atomic activation and candidate-machine/quorum behavior remain untested.

Targeted tests cover exact cells/one-hot vectors, reserved zeros, UNKNOWN and HOLD
mapping, unverified promotion, context/oracle contradictions, allocation/prefix
collisions, profile activation changes and atomic pre-commit failure.

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_observation_sources.py
python3 -m unittest discover \
  -s machine_factory/domains/energyInfrastructure/tools -p test_observation_sources.py
python3 machine_factory/domains/energyInfrastructure/tools/run_observation_source_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack \
  --manager-root ../RealityEngine_Manager
```

The existing isolated test-only peer link is reused; no new network route,
installed trust or running service changes. This advances EI08/EI09 preparation
with one authored factory candidate and without runtime admission. All 43 integrated
cases remain NOT_RUN and control remains DENY.

The [factory candidate](observation-candidate-machine.md) is now authored with
97 exact disjoint patterns and is hash-bound by this profile. Its native engine
execution, reservation and registration remain unverified/inactive.
