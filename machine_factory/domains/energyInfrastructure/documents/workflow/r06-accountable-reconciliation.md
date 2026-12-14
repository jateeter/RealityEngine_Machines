# R06 accountable reconciliation — proposed policy and read-only assessment

Status: implementation proposal for engineering review, 2026-12-14. This is not
an owner disposition, independent review, operational authorization or closure of
R06-C04. The original review/workplan and nominal lifecycle are unchanged.

## Responsibility and decision record

An observation/analysis specialist may assemble evidence and recommend a
classification. It cannot approve its own recommendation, sign as the reviewer,
restore authority or execute an old command. The accountable reviewer records
identity, engineering competence/scope, authorship/ownership and conflicts,
rationale, conditions, exact assessment digest, source revisions and raw-evidence
references. John Teeter's existing author/owner role must remain disclosed;
that role does not establish independent review. Organizational certification
and domain admission remain separate decisions with their existing trust policy.

A review record must identify one old writer scope, one plant binding/run, the
service/intent records, exact command and receipt digests, the reconstructed
journal head and any missing evidence. Accept, reject and request-more-evidence
are explicit dispositions. No elapsed timeout, fresh enrollment, LLM confidence,
missing ACK or absence of a journal match supplies an approval.

## Read-only assessment implemented now

`tools/operating_reconciliation.py` opens existing owner-private SQLite stores in
read-only mode, refuses missing stores and WAL mode, and holds DELETE-mode read
transactions on service, intent and plant through source-bound reconstruction.
It verifies the contract/plant/writer/action and historical Source joins,
command hash, unique matching applied event and exact ACK receipt/readback.
An acknowledged service must additionally match its intent, journal head and
observation. Later events after an ACK are deliberately unsupported in this
first scope and require further review. No database is created or rewritten.

| Classification | Meaning and required next review |
| --- | --- |
| EMPTY_INTENT_UNRESOLVED | An existing intent store has no reservation. This does not prove no execution elsewhere or authorize clearing the service. |
| PENDING_NO_MATCHING_COMPLETION | The reconstructed local journal has no matching applied event. Keep blocked; investigate solver/device/external evidence. Never infer NOT_EXECUTED. |
| PENDING_MATCHING_COMPLETION_NO_ACK | Matching local simulated completion exists, but durable ACK is missing. Preserve PENDING and the receipt evidence; never retry or synthesize an ACK automatically. |
| ACK_MATCHING_COMPLETION_SERVICE_PENDING | Exact durable command/receipt/readback match, but service ACK is missing. Preserve both records pending accountable disposition. |
| ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED | Exact intent and service ACK joins match. Current Source removal and authority revocation are still unassessed. |

All reports retain DENY, a blocked service and pending accountable review.
Source removal and authority status are explicitly NOT_ASSESSED. Evidence hashes
are consistency identifiers, not signatures or rollback defense. Shared local
read locks protect the captured database records during reconstruction; they do
not lock native Sources, external devices or authority stores, and do not
constitute distributed atomicity. Owner-private SQLite can be replaced by its
trusted owner. No live native execution or permission is requested.

Example (private paths must reference existing stores; successful assessment
exits 2 and prints a sanitized report):

```bash
python3 tools/operating_reconciliation.py \
  --service-directory /private/path/service \
  --intent-directory /private/path/intent \
  --plant-directory /private/path/plant \
  --scope ORIGINAL_64_HEX_WRITER_REVISION --run-id ORIGINAL_RUN_ID
```

Scopes without an existing intent store, retired scopes, changed source/contract
history, contradictory joins, duplicate command identities, missing stores and
unsupported journal modes refuse assessment. No copy/reseed/rebinding is an
acceptable way to make them pass. Earlier checkpoints remain evidence at their
original pinned revisions.

## Remaining implementation sequence

1. Review this proposed policy and each classification's operating envelope.
   Preserve accountable decisions and conflicts against exact evidence hashes.
2. Extend assessment to pre-intent windows with explicit absence evidence,
   utility request/consumption joins, later-journal cases and external/native
   Source lifecycle scope. Do not treat a missing database as an empty slot.
3. Define trusted, fresh evidence for revoking the old enrollment and confirming
   removal of every relevant native/external Source. A dead process, expired TTL,
   hard-coded registration flag or inspection-only replacement Source is not a
   substitute. Unknown evidence keeps the scope blocked.
4. Implement a separately authorized, compare-and-swap disposition API with an
   append-only review/audit record. Bind it to exact service/intent/plant and
   authority/Source evidence digests, and refuse stale, duplicate, conflicting or
   unauthorized dispositions. Define the terminal representation and compatibility
   with new-session admission before changing the service lifecycle. Never clear
   or reuse the old intent slot or command ID; never rewrite historical ACKs.
5. Test fault windows around authorization, evidence recheck, disposition commit
   and readback. Show that interruptions cannot unlock a scope, replay a command,
   restore a lease or partially claim successful retirement. Separate database
   commits require explicit reconciliation; distributed transactions are not
   assumed or required by this proposal.
6. Run the reviewed recovery sequence and a fresh complete AC01 case under its
   pinned nominal envelope. Obtain accountable acceptance, independent review
   where required, and separate certification/admission. The ten bounded fault
   windows alone do not satisfy these gates.

Until the disposition API and its evidence/authorization checks are qualified,
this module is analysis only. It supplies neither a recovery endpoint nor an
automatic path from blocked to RETIRED or a new operating scope.
