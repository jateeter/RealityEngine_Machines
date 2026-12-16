# Owner acceptance and scoped workflow-proof baseline recorded

16 December 2026. John Teeter explicitly responded:

> Accept the observed run solely as nominal workflow proof, retaining the continuing conditions. Continue with the next step.

The [additive owner receipt](ac01-nominal-owner-acceptance-receipt.json) records that
direct-chat decision against the exact published acceptance request, evidence,
execution ID, source commit, result, signed execution review, contract and continuing
conditions hashes. The accepted result is the genuine complete nominal software run
published in PR #571: all ten criteria, five native voters, 125 member calls and
five ACK/readback/retirement paths, completed in 552.965 seconds without retry.

Acceptance is **nominal workflow proof only**, with all continuing conditions.
John's author/owner relationship remains explicit. Competence, conflict and purpose
are attributed to the prior signed execution review; no new credential, independence
or rationale testimony is invented. The acceptance response is direct chat, not a
new cryptographic acceptance signature. The original signed execution and run
reports remain immutable snapshots whose case-acceptance fields were false at
execution/publication time. The later receipt supplements them rather than
rewriting their flags or signatures.

The next workplan step is concrete: a [scoped baseline receipt proposal](ac01-nominal-baseline-receipt-proposal.json)
binds that receipt and the original 43-case baseline. Its proposed projection
records AC01 as `ACCEPTED_NOMINAL_WORKFLOW_PROOF_WITH_CONTINUING_CONDITIONS`, with
one scoped result and zero general acceptance passes added. All other 42 rows
retain their original NOT_RUN status. The proposal remains an immutable **PROPOSED_NOT_APPLIED** snapshot. Under the
owner’s explicit acceptance and direction to continue, a separate
[scoped baseline receipt](ac01-nominal-workflow-proof-baseline.json) has now been
materialized. It records AC01’s accepted nominal result while preserving the
original general statuses for all 43 cases. No canonical case, factory asset,
default trust policy or condition disposition has changed. It is outside the sealed runtime package so the execution-source and
prepared-contract bindings remain intact.

`python3 scripts/verify-ac01-nominal-acceptance.py` checks the exact response,
reviewer class, hashes, continuing conditions, prior-statement provenance, published
Git ancestry and genuine signed-run evidence, then verifies that the proposal
preserves the complete inventory and does not apply itself. It grants no execution
permission and signs nothing. Tests reject widened scope, invented independent
review/signatures, changed evidence or execution IDs, waived conditions, broader
recovery, other-case promotion and silent baseline application.

C05-P07's accountable disposition and baseline-proposal preparation are complete
for the accepted nominal author/owner workflow-proof scope. The separate scoped baseline is recorded; generalized AC01 release acceptance
remains separate. Independent
engineering review, physical/deployed/protocol qualification, certification and
corpus admission remain outside this disposition; no such authority is granted.

`python3 scripts/materialize-ac01-nominal-baseline.py` verifies the recorded
scoped baseline against the exact accepted receipt and proposal. Its explicit
`--write` mode creates only that separate documentation baseline and refuses
to overwrite an existing file. It cannot edit canonical cases, apply trust or
grant execution/certification/admission. The owner’s acceptance and instruction
to continue are the application authority; no additional reviewer decision is
inferred or invented.
