# First-window pre-intent and utility assessment

2026-12-14 — TEST_ONLY evidence assessment, not a reviewer disposition or an
extension of the nominal operating envelope. This supplements the
[proposed reconciliation policy](r06-accountable-reconciliation.md).

`tools/preintent_reconciliation.py:assess_preintent` covers only the initial
PROVISIONED service with one historical inactive Source-provisioning event and
an event-free, source-bound plant journal. It observes the original private
owner directory's `intent` path absent before and after assessment. An existing
empty store, partial directory or dangling link refuses this path. Missing
service, utility or plant stores are never created or treated as empty.

The assessor holds local DELETE-mode service, plant and utility read transactions
through reconstruction and signature checking. It rechecks the original pinned
test signer's certificate/signature and exact utility envelope, scenario,
candidate, plant binding, full journal digest, state token and first scheduled
command. Unconsumed state must have nextStep=0, lastEvaluationMs=-1 and no receipt.
Consumed state must have nextStep=1 and the exact request/statement/signer receipt,
with its recorded evaluation time inside the original validity interval. Neither
path invokes the utility consumption API or changes its replay cursor.

| Result | Permitted conclusion |
| --- | --- |
| PREINTENT_UTILITY_UNCONSUMED_REQUIRES_REVIEW | The captured utility store is pristine and the supplied signed first request matches. This does not authorize consuming it now. |
| PREINTENT_UTILITY_CONSUMED_REQUIRES_REVIEW | The captured one-use receipt matches the signed request and initial plant. This is not a plant completion or permission to retry. |

Both reports retain DENY, blocked scope, pending accountable review, unassessed
current authority and Source-removal status, and zero full acceptance cases.
Original request signature validity is not current schedule freshness or current
operational authority. Historical provision readback is not a live Source probe.
The report's intent absence is explicitly ABSENT_AT_BOTH_OBSERVATIONS_NOT_HISTORICAL_PROOF.
A creator can race between absence observations; directory file identity and
second observation detect some changes, not historical create/remove cycles.
No local database lock freezes that filesystem history, native/remote state or
authority. This limitation is acceptable only because no disposition, permission
or retirement is performed. A future disposition API needs separate fresh,
trusted evidence and synchronization; this report alone cannot unlock it.

Invocation is through the Python API:

```python
assess_preintent(service_directory, owner_directory, plant_directory,
                 utility_directory, original_writer_revision, original_run_id,
                 expected_utility_certificate_pin, original_certificate_pem,
                 original_signed_request_envelope)
```

Keep input coordinates, certificates and signed request in their approved private
store; do not embed credentials in command-line arguments or tracked examples.
For historical journals, use their complete original source package for existing
helper/simulator imports before loading this new assessor. Do not relocate stores
(the plant binding includes the path), reseed, alter manifests, substitute signing
identities or weaken a source guard to make historical data pass.

Qualification uses real cryptographic signatures and actual local SQLite/simulator
operations. Test Source events are explicitly synthetic fixtures. Read-only
assessment of retained F01/F02 snapshots is not a new native execution and does
not extend their original reference-worker qualification. Owner-private evidence
and hashes are not authenticated or rollback-proof against the trusted owner.

Remaining: later-window utility/command/receipt joins, current old-enrollment
revocation and native/external Source-removal evidence, accountable decision
records and a stale-evidence-resistant disposition API with fault qualification.
R06-C04 and the reviewed complete AC01 run remain open, as do separate review,
certification and domain admission.
