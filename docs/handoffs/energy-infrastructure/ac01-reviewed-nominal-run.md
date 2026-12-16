# Fresh reviewed nominal run — workflow proof, awaiting case disposition

16 December 2026. Under the owner-signed exact execution decision, the separate
complete runner returned **EXECUTED_COMPLETE_SIMULATION_PASS**, exit **0**, after
**552.965 seconds**. This is genuine reviewed nominal software execution, with
`qualificationFixture=false` and `completeCaseExecuted=true`.

| Observation | Result |
| --- | --- |
| Executed source | `949adc026de21e6035590e0ea1b4d1ca36c3752d` |
| Exact contract | `48a8c691819c282cf48a00d88f835acdb4e617f422b072b4f45b907a744469d5` |
| Criteria | All ten: PRE01–PRE03, schedule, PCC, ramp, protection, electrical, service and evidence/oracle |
| Native comparison | Five pinned reference cores; 125 member calls; no followers |
| Operational path | Five distinct scopes; five durable ACK/readbacks and Source retirements |
| Numerical validation | 1,435 electrical checks; 886 ramp checks |
| Final service boundary | PCC and series contacts OPEN; frequency UNKNOWN; critical load unserved at one second |
| Unserved energy | 0.2291666666666659 Wh, consistent with the accepted nominal service-loss oracle |
| Retry | None |
| Read-only confirmation | Original stores rechecked; five adverse mutations refused; zero adapter calls |

The [portable packet](ac01-reviewed-nominal-run-evidence.json) contains the actual
signed owner execution review, exact contract/overlay, recorded native vote/trace
joins, utility envelopes and certificates, ACK/readback and Source-retirement
observations, source ancestry, and raw-artifact hash commitments. Original private
stores, journals, grants, PKI and command paths remain outside the source repository.
The public trust projection omits the original local public-key path. Its digest
is not represented as the original private policy digest; that original canonical
digest is retained as a separate commitment.

`python3 scripts/verify-ac01-nominal-run.py` checks the executed Git archive and all
1,201 asset hashes, owner signature at recorded completion, key rotation binding,
seven exact parent execution decisions, all ten criteria, five-voter observations,
ACK/readback and lifecycle joins, and five recorded utility signatures/identities.
This is archived evidence integrity, not reexecution, independent attestation or
current execution permission. The original fixture rehearsal remains separately
classified and verified; it has not been promoted into this result.

The run uses pinned native reference cores and simulated assets. It does not
qualify current deployed engine routes, physical equipment, live specialists,
broader recovery, BACnet/MQTT/OASIS wire conformance or carbon accounting.
Electricity carbon intensity remains uncomputed. Previously accepted continuing
conditions remain, including assumed contact independence, finite service loss,
separate clocks/accounting boundaries and limited first-window recovery scope.
John Teeter's review remains author/owner review, not independent engineering review.

The signed execution decision did not accept the case. `caseAccepted`,
`caseBaselineUpdated`, `independentCertification` and `domainAdmission` remain false;
no acceptance passes were added. The original case baseline and frozen factory
package remain unchanged. Publication lives outside the package to preserve its
executed source and contract bindings.

Next is an explicit disposition on the [acceptance request](ac01-reviewed-nominal-run-acceptance-request.json):
accept the observed complete nominal simulation solely for proof of the domain
acceptance workflow, retaining all continuing conditions. That disposition must
be recorded separately before proposing a baseline receipt. Certification and
corpus admission require their separate workflows and are not inferred here.

## Subsequent owner disposition

The owner has now accepted the observed result solely as nominal workflow proof
with continuing conditions. See the [additive receipt and baseline proposal](ac01-nominal-acceptance-and-baseline.md).
The execution-time flags above remain historical snapshots; they are not rewritten.
The later disposition is not independent certification or domain admission.
