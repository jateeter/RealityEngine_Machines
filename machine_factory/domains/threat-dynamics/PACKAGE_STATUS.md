# threat-dynamics package status

Factory lifecycle: **CANDIDATES_BUILT_NOT_ADMITTED**. Package `0.1.0`. The 11
candidate machines are in this package's `machines/`. Nothing is under the
repository's `machines/domains/`, and no runtime file is changed.

The steps are ai-governance-regime's (its PACKAGE_STATUS.md, GOV-SD-02).

| # | Step | Produces | State |
|---|---|---|---|
| 1 | Intake | `admission-source-manifest.json` (by sha256), `REVIEW_QUEUE.md`, `tools/verify_package.py` | **done** 2026-11-25 |
| 2 | Scope | `scope-decisions.json` TD-SD-01..09 | **decided** 2026-11-25 (from GOV-SD-10, 11, 12, 16; amendments approved, TD-SD-07; output latch TD-SD-08; band relocated `[19936:20255]` TD-SD-09) |
| 3 | Sources | `source-requirements.json`, `source-reference-map.json` | **built** 2026-12-14: SP 2400-102e2026 ipd pinned by sha256; 11 controls and all 33 signals staged across M1 (14) / M2 (19) (TD-R02 staged; real adapters pending M1/M2 implementation) |
| 4 | Asset catalog | — | not applicable: the domain has no governed documents |
| 5 | Machine conversion | `machines/*.json`, `semantic-amendments.json` | **built** 2026-11-25 (relocated 2026-12-13 per TD-SD-09) |
| 6 | Families and runbooks | `families/*.json`, `runbooks/*.md`, `runbook-resolution.json` | **built** 2026-12-14: 8 observe-only accountable families + 8 runbooks resolving all 11 machines |
| 7 | Agents | — | none: observe only (TD-SD-02) |
| 7a | Sources and simulations | `threat-sources.json` | **built** 2026-11-25 (relocated 2026-12-13 per TD-SD-09) |
| 8 | Acceptance | `acceptance/acceptance-cases.json`, `acceptance/live-run-2026-11-26.json` | **synthetic suite built** 2026-12-14 (22 cases across all 11 machines + 3 published lanes); live run recorded 2026-11-26 (45/45 on 5 engines); re-verify 5-of-5 TLS extension-corpus run at relocated band `[19936:20255]` |
| 9 | Admission | `scripts/approve-domain.sh plan`, then `prepare` | open; before ai-governance-regime (TD-SD-06) |
| 10 | Deployment | `deployments/` | open |

## Step 5 and 7a record (2026-11-25)

- **Consumed:** SP 2400-102e2026 ipd §4.1–4.7 and §5.1.3; ai-governance-regime's
  `governance-sources.json` (the three signals it takes from this domain);
  SURFACE_SPEC.md Sources & Sensors; the PE's simulated-source sample in C++
  `reality.cpp` and Manager `PerceptionEngine.ts`.
- **Produced** by `tools/build_machines.py`:
  - 11 machines: THR01–07, one per NISTAML.061–.067; THR08, 09 and 10; and
    THR00;
  - 69 CESs (50 in the observers, 19 in THR00), 63 fixtures;
  - `threat-sources.json`: 33 signals, 3 published lanes, 45 simulations
    (20 adversarial, 15 near-miss, 10 nominal).
- **Layout:** band `[19936:20255]` (relocated 2026-12-13 per TD-SD-09 from `[17440:17759]` to clear `mutation-notification` `[17408:19455]` and sit above `ai-governance-regime` `[19456:19925]`):
  - inputs `[19936:20095]`, 16 cells per machine;
  - outputs `[20096:20175]`, 8 each;
  - roll-up input `[20176:20202]`;
  - roll-up output `[20203:20205]`.
- **Verified:** `python3 tools/verify_machines.py` passes:
  - schema-valid against `schemas/machine.schema.json`;
  - one pattern per CES; nothing cloneable;
  - no decision outputs, agents or latches;
  - regions clear of governance, the corpus, reserved ranges and the clone
    space;
  - names unique, `THR` free;
  - a reproducible build;
  - 63 fixtures replay;
  - 45 simulations replay through the ISRE their Sources compose, one
    simulated Source per input cell;
  - the published lanes match `governance-sources.json`;
  - every class has adversarial and near-miss simulations, and every
    confirming and gate CES is fired by one.
- **Not done:** producers (TD-R02).
- **Live run 2026-11-26:** 45 of 45 simulations agree 3-of-3; Rust and Go agree on all 45; output persistence found (TD-R08).
- **Approved 2026-11-25:** TD-SA-01..06 (TD-SD-07, TD-R03 closed).
