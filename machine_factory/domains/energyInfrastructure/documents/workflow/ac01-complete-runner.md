# Separate reviewed complete nominal AC01 runner

The C05-P01 read-only overlay is `tools/ac01_review_overlay.py`. It verifies the
frozen readiness/condition packet, recorded child decisions, additive R01-C02 and
R06-C04 owner dispositions and exact evidence hashes. It retains all 39 conditions,
ten criteria and seven pending parents, preserves scoped C04 closure, and grants
no execution permission. Historical records and the original partial runner stay
unchanged. New runtime code is bound separately by the execution contract.

`tools/run_ac01_complete.py` is a separate complete-case implementation. It uses
actual five-step native utility/plant/control execution and an independent final
validator. It neither changes `acceptance/cases.json` nor issues case acceptance,
certification, production authority or domain admission.

## Admission before execution

`python3 tools/run_ac01_complete.py --preflight` returns 2 with zero workers and
adapters while the required signed review/runtime binding is absent. The default
`acceptance/ac01-complete-review-policy.json` has no enrolled reviewers. Existing
chat decisions, certification appointment and unsigned overlay are not this
execution authorization. No review key is automatically generated or enrolled.

The trusted operator supplies exact source/toolchain bindings using the ordinary
native worker arguments (`--help`), a fresh out-of-source `--work-dir`, a canonical
`--execution-id` UUID and `--openssl` path. `--prepare-review-contract <private-file>`
exports the exact proposed contract without creating the work directory, building
workers, generating PKI or dispatching. Its expected exit is 2, not an approval.

An explicitly enrolled reviewer signs `AC01_NOMINAL_EXECUTION_REVIEW_DECISION`
using the existing SHA384 envelope convention. The payload binds contract,
overlay and conditions hashes; exact nominal scope; the seven pending parent
execution-scope decisions; reviewer identity/class, competence/conflicts/rationale;
unique decision ID; bounded issue/expiry times; and fixture classification.
Those scoped execution decisions retain continuing conditions and do not accept
the case or independently certify the reviewer. The original parent records are
not overwritten. Author/owner review stays labeled as such.

Execute with original owner-private `--review-decision` and `--review-policy`
files. Reviewer policy requires an enabled scope/class-bound principal, pinned
public-key-file SHA256, `mayAuthorizeNominalSimulation`, and explicit
`qualificationOnly` classification. `allowQualificationFixture` is required for
rehearsals. No model chooses the policy or supplies a trusted key. The execution
contract binds the exact private work location and execution UUID, so the same
review cannot silently move to a different work scope. Existing work is never
reseeded or automatically resumed.

Input hashes, policy/review signature and expiry are rechecked before native work,
between requests and around final validation. Native group publication also
enforces the review deadline. Tracked source inventories cover every voter,
including Rust/Go files, plus CI/localAI integration sources; tool/JAR/SDK launcher
bytes and the shared transport/voting contracts are pinned. These are explicit
bounded software provenance checks, not independent compiler/build attestation or
host rollback protection.

## Fresh five-voter execution and independent joins

The new `CompleteNativeGroup` imports CI's shared voting set and requires every
member's matching decision before publication. It records all five native
results and exact traces, and revokes on disagreement, missing member, expiry or
source drift. Rust and Go are voters in this fresh profile. Compilation utilities
retain their historical naming; that metadata is not current voting proof.
Historical three-voter/two-follower execution is neither relabeled nor accepted
as current comparison evidence. The new profile does not claim deployed quorum
or full engine-route release qualification.

The final validator reads actual private plant/intent/service/authority stores
and original owner artifacts. It joins all ten criteria to exact command order,
five distinct scopes, signed utility envelopes and bilateral TLS identity/age,
25 member calls per owner, durable ACKs, independently checked ramp/electrical
samples, raw meter/energy quantities and Source expiry/removal. It checks the
separate final relay, committed electrical trip, UNKNOWN island frequency and
the accepted finite service loss against the distinct R05 analytical oracle.
It rejects a partial report even if its statuses/booleans are changed to PASS.
Broker/agent task acknowledgements cannot substitute for actual plant readback.

The nominal model, sign/units, five requests and numerical/metrology constraints
remain fixed. Carbon intensity stays uncomputed. No command follows the trip and
no uncertain completion is automatically retried, cleared or granted permission.

## Outcomes and retained evidence

Missing admission is `BLOCKED_NOT_EXECUTED` (preflight exit 2). An attempted run
that refuses/fails returns 1, retaining its private failure and no success claim.
A genuinely reviewed and validated fresh nominal run returns 0 and
`EXECUTED_COMPLETE_SIMULATION_PASS`, with case acceptance/baseline/admission false.
All ten criteria must pass; a plan, test count or status flag is insufficient.

`--qualification-rehearsal` requires explicitly fixture-enabled review trust.
Fixture-only reviewers cannot authorize real complete-case results, even by
signing a payload with its fixture bit cleared. A fully observed fixture workflow
returns 2 / `QUALIFICATION_REHEARSAL_COMPLETE`, with completeCaseExecuted=false
and zero complete-acceptance passes. It tests the runner without fabricating
John Teeter's parent-review approval or independent certification.

Private files include the execution contract, exact reviewer approval, original
owner artifacts, native observation bundle and final result. Keep PKI/grants/raw
stores outside source. `--validate-only` inspects existing observations under the
same fresh review, never dispatches, and does not overwrite the original result.
It is not automatic recovery. The runner's final record explicitly labels this
invocation as validation-only with zero adapter calls.

R06-C05 remains open pending the actual required reviews and fresh complete-case
evidence. R06-C04's accepted nominal scope stands. MQTT TLS/simulator/services,
LoRa.x.MQTT and BACnet-wrapper evaluation remain deferred under Machines #547 /
CI #1066. SOAP/WSDL remain conditional specialist integrations; no new formal
FSGIM or UCEF/HLA runtime prerequisite is added.

## Recorded implementation qualification — 15 December 2026

The portable [rehearsal packet](../../../../../docs/handoffs/energy-infrastructure/ac01-complete-runner-rehearsal-evidence.json)
records the frozen runtime input commit, exact execution contract, signed
TEST_ONLY review, five owner vote/trace extracts, ACK/readback hashes, retired
Source scopes and finite final service loss. It contains no private key or local
runtime path. `scripts/verify-ac01-complete-runner.py` checks its source ancestry,
executed manifest, fixture signature and recorded joins on another checkout.
This is evidence integrity, not replay or independent approval. All ten criteria
have observations; PRE03 remains fixture-only and unapproved. A fresh genuine
execution still requires accountable exact-scope review and enrolled trust.
