# Fresh native C++ core candidate rehearsal

The [runner](../tools/run_cpp_observation_candidate.py) freshly compiles the
[C++ harness](../tools/probe_observation_candidate_cpp.cpp) with the current
RealityEngine_CPP core sources named by its Makefile. It loads the exact factory
candidate through load_machine_from_json_string and steps the real
PerceptualSpaceRuntime. This is native core execution rather than the previous
offline Python classifier lookup.

The build and executable stay in an automatically cleaned private temporary
directory. Existing CPP objects/binaries, services and regression worktrees are
not rebuilt or modified. No HTTP listener, PE service or Source registration is
started. INSTANCE_CLOCK_DIR is isolated for the child. The runner records the CPP
commit/dirty state, source manifest, candidate/harness/binary digests and compiler;
it rejects source/header-inventory or candidate/harness changes during the run.
The manifest covers the Makefile, selected CPP sources and owned .hpp headers;
external SDK/Boost/OpenSSL headers and libraries are not a hermetic release lock.

## Observed native results

The local run used clean RealityEngine_CPP commit
e23fa0cf105cfef6ef7cc6495220cc9d17fb945f and Apple clang 21. The candidate digest
was 8876ff42c84992449a1395da05cd6b03b02c561084cd5f97e995aba22308e5d5.

- All 97 fixtures emitted the expected native machine and merged output vectors.
- Global output cells matched [98016,98032); input was [97984,98016).
- Native required dimension was 98032, explicitly allocated in this isolated core.
- A repeated ELIGIBLE frame emitted a new result.
- Explicit HOLD and UNKNOWN frames replaced the preceding classification.
- A subsequent valid ELIGIBLE frame restored data classification only.

The runner first applies canonical schema/one-CES-one-pattern and the independent
131,072-input binary oracle. The harness then compares actual native outputs with
the candidate's declared fixture outputs. Six pure boundary tests protect source
inventory parsing, result counts/scope and contradictory retention claims. Hosted
checks run those cheap tests; the actual fresh native build is a separate local
verification requiring installed native dependencies.

## Confirmed activation blocker: silence is not invalidation

After an ELIGIBLE result, the harness supplies an unmatched all-zero status input
while carrying the previous output cells in the global seed. The core emits no
new machine output, and the old [0,0,1,...] ELIGIBLE classification remains in the
output region. Starting from a zero output seed instead leaves that region zero.
The latter is caller-provided clearing, not automatic native expiry.

This is a specific observed seed/retention behavior, not a claim that every
unmatched input always retains output or that the core violates its contract.
It demonstrates why an integration cannot treat missing input, expired/inactive
Sources or an all-zero frame as an UNKNOWN transition. Explicit valid UNKNOWN
and HOLD status frames did overwrite the prior classification in this core test.
A later eligible classification is not incident recovery or operating permission.

The native Source drafts still lack TTL, atomic live updates and an independently
enforced invalidation/lease mechanism. Source/adapter loss must not leave a
previous eligible classification usable indefinitely. Before activation, the
Energy integration must implement and test that boundary through actual PE
composition, including writer loss, stale data, clock/config changes, unmatched
input and recovery. A watchdog that disappears with the adapter is not proof of
independent invalidation. This finding is tracked under EI09, not silently
accepted as a passing activation result. The report always sets activationAllowed
false and lists the blocker separately from the 97-fixture result.

## Scope and reproduction

This verifies one C++ core build, with one machine and an explicitly sized
in-process vector space. It does not verify C++ HTTP/PE loading, service vector
capacity, real Sources, LSP/Scala behavior, quorum parity, writer contention,
expiry/atomic ingress, DI nodes or production deployment. The complete candidate
runtime-verification flag remains false. No network route, installed trust,
operating authority or active domain reservation is added. All 43 integrated
acceptance cases remain NOT_RUN and domain admission remains unperformed.

From the Machines repository root on macOS with project Node dependencies,
Apple C++ tools/SDK and installed Boost/OpenSSL:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_cpp_observation_candidate.py \
  --test-only --cpp-root ../RealityEngine_CPP
```

Missing dependencies or unexpected native behavior fail the run. No installation,
source repair, cached-object fallback or automatic retry is performed. Binaries
and raw local reports are not committed; this document records the bounded result.
