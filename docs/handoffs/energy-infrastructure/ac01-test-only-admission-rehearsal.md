# TEST_ONLY energy-infrastructure admission rehearsal

18 December 2026. The owner requested the next TEST_ONLY admission rehearsal
within the previously accepted nominal workflow-proof scope. The existing
prepare/submit/finalize state machine ran in disposable local Git repositories
with explicit native, toolchain, forge and reviewer fixtures. It created no
production domain approval, tag, release, deployment or certificate.

| Retained observation | Result |
| --- | --- |
| Executed source | `97ff100374de2f17eaa99efb9c56f9eda062f2a8` |
| Actual input candidate | One existing factory extension: `ENI_EXT_ObservationQualification` |
| Source identity | `energy-infrastructure` → `machine_factory/domains/energyInfrastructure` |
| Source canonical manifest | Entry absent before/after; source unchanged |
| Positive rehearsal | Exit 0; 46 successful fixture gate events; two fixture scopes |
| Workflow stages | PREPARED_PENDING_GITHUB_REVIEW → SUBMITTED_PENDING_GITHUB_REVIEW → APPROVED_MERGED, inside the fixture only |
| Negative rehearsal | Exit 1; intentional reasoning failure exits 7 at event 32; FAILED_NOT_APPROVED; no approval receipt or release fixture |
| Production boundaries | Four real guard calls rejected the test state, both scope receipts and production finalization |
| Native parity in admission stages | NOT_RUN: scope/native adapters are fixtures |
| Independent signoff | Waived only for this owner-requested workflow test; no independent review asserted |
| Manager live loading | NOT_RUN: fixture manifest only |

The [waiver/context record](ac01-test-only-admission-waiver.json) preserves the
owner's `do next` direction, preceding TEST_ONLY next step and prior accepted
nominal scope. It is a contextual authorization record, not an invented verbatim
new waiver statement, digital signature or production waiver. No independent
APPROVED reviewer event is fabricated; the simulated review record explicitly
states WAIVED_FOR_WORKFLOW_TEST and independentReviewPerformed=false.

The harness now supports the factory-only energy extension candidate without
changing production inventory/admission rules. It preserves the existing IFRS
path and uses the configured factory-folder alias in the disposable repository.
It does not rewrite or promote the 187 legacy energy clones. Their identity,
coverage, standards mapping and qualification requirements remain separate.
No energy-infrastructure entry or machine is added to the real canonical corpus.

The [portable packet](ac01-test-only-admission-evidence.json) retains redacted
stage/event metadata, scope receipts, simulated forge records, exact source/
workflow/harness/candidate/waiver hashes and raw-log commitments. Original ledgers,
local repositories and failure logs remain in the task-owned evidence directory.
Command paths are omitted; projection hashes are not claimed to equal original
raw-file hashes. The source waiver and its sorted-format consumed copy have
separate byte hashes and are checked for the exact expected serialization.

Run `python3 scripts/verify-energy-test-admission.py` to check the archived
source bindings, TEST_ONLY classifications, candidate coverage, all 78 event
commitments, failure retention and production refusals. This verifies recorded
control-flow evidence, not reexecution, native parity or independent attestation.
The separately accepted genuine AC01 nominal run is linked context, not a
substitute for native evidence in these fixture admission stages.

The control-flow proof covers the fixture candidate and these transitions only.
It does not complete the other 42 integrated cases, broad candidate migration,
production readiness, physical/deployed/protocol qualification, independent
organizational certification or corpus admission. Those processes retain their
normal evidence and accountable-review requirements. No live engines or global
trust/configuration were changed, and no private signing key was accessed.
