# Factory observation-qualification candidate

[ENI_EXT_ObservationQualification.json](../candidate-machines/ENI_EXT_ObservationQualification.json)
is the first authored Energy Infrastructure factory candidate. It classifies
observation-status snapshots into UNKNOWN, HOLD or ELIGIBLE_SIMULATION_DATA.
It is a signal-monitor with cloning disabled and no agent binding, command,
trigger endpoint, dispatch transport or operating-authority output. Its governance
metadata explicitly leaves the production owner/SLA unassigned; no example
contact, invented operator approval or admission receipt is substituted.
Descriptive RAG rules label data classification only, including GREEN for data
eligibility; those labels are not operating permission.

## Exact input/output contract

The candidate uses the first extension block after the 187 historical seed
blocks: input [97984,98016), output [98016,98032), with the remaining 16 routing
cells unused. These remain unreserved factory windows. Its input matches the
[inactive Source draft](observation-source-bindings.md): four one-hot point-status
groups, one aggregate-status group, one signature group, then 15 reserved zeros.
The output is 16 cells: UNKNOWN, HOLD, ELIGIBLE_SIMULATION_DATA, then 13 zeros.
No legacy energy lane, Source, machine identity or implicit bus is reused.

There are 81 point-status combinations under VERIFIED and 16 combinations without
ELIGIBLE points under UNVERIFIED, for 97 admissible exact binary patterns. The
aggregate is UNKNOWN if any point is UNKNOWN, otherwise HOLD if any point is
held, otherwise ELIGIBLE. An unverified signature cannot coexist with eligible
points. Each CES has exactly one event and one unique pattern, with its own
input-sequence fixture and expected output. No command/action is emitted.

The [builder](../tools/build_observation_candidate.py) reproduces the JSON.
Identity checks now report one actually authored factory extension and verify
its filename/ID set, while all 187 seed adaptations remain PLANNED_NOT_AUTHORED.
Their original bytes/import hashes are preserved. Source bindings validate the
candidate against its producer and pin its exact bytes. Changed code/configuration
pins refuse existing inbox reopen; no automatic migration occurs.

## Verification completed

The [verifier](../tools/verify_observation_candidate.py) loads the canonical machine
schema with its actual referenced schemas and invokes the repository's own
one-CES/one-pattern checker. It compares the declared patterns to an independently
implemented binary oracle across all 131,072 combinations of the first 17 cells,
with reserved cells zero. Exactly 97 patterns match. Tests also cover nonzero
reserved cells, nonbinary values, aggregate contradictions, unverified eligible
inputs, duplicate patterns, artifact mutation and identity inconsistencies.

The [explicit combined probe](../tools/run_observation_candidate_probe.py) performs
actual isolated mTLS acquisition, detached signatures and independent scenario
screening, then normalizes 34 inactive Source bodies through Manager's real
TypeScript implementation. It looks up the resulting vectors against the actual
candidate artifact: normal data maps to [0,0,1,...], and correctly signed false
voltage maps to [0,1,0,...]. This final classifier lookup is offline Python,
not native engine execution or a proof of native CES timing/arbitration.

## Remaining runtime and admission work

No candidate file is copied into machines/domains, no active domain manifest/range
is added, and no Source is registered/activated. The Source bodies remain constant
snapshots without TTL or atomic live updates. Cross-runtime/service loading and capacity, source
writer ownership/contention, output timing, expiry/invalidation, quorum behavior,
PE-level output retention, expiry and recovery remain unverified. Inputs
outside the 97 patterns have no declared match; the local oracle's refusal does
not prove that a native engine clears a previous output. A runtime lane must test
that behavior explicitly before downstream use.

Passing means snapshot data eligibility only. It does not prove physical truth,
UTC calibration, broad DER/SOC/model consistency, grid stability or safe switching.
The independent screen remains a narrow steady-state fixture range check.
Control remains DENY, all 43 integrated acceptance cases remain NOT_RUN, and domain
admission remains unperformed. Genuine independent admission review remains
required through the official workflow.

From the Machines repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_observation_candidate.py
python3 machine_factory/domains/energyInfrastructure/tools/build_identity_plan.py
python3 machine_factory/domains/energyInfrastructure/tools/verify_observation_candidate.py
python3 machine_factory/domains/energyInfrastructure/tools/run_observation_candidate_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack \
  --manager-root ../RealityEngine_Manager
```

The probe reuses the existing isolated test-only mTLS link and disposable PKI.
No installed trust, running service or network route changes.

A separate [fresh C++ core rehearsal](cpp-native-candidate-rehearsal.md) now
passes all 97 fixtures and explicit status transitions using the native loader
and runtime. It confirms that unmatched input with a carried prior output seed
retains ELIGIBLE classification. This is a recorded activation blocker, not
proof of safe expiry or quorum behavior.
