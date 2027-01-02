# PR #613 non-author review and corrections

V0.0.4 only. V0.0.3 stays closed, CI #1267 stays on hold and remaining Mosquitto work stays open. No market peer activation, standards claim, certification or acceptance is supplied by this record.

## Actual review and reproduced findings

The owner requested non-author review. Claude Code, using its existing configured model `claude-opus-5-5`, reviewed exact head `9341cc8e5a7f67974f78b57c6ecebc242ab8fd2d` in a separate no-tools invocation. No model override, source edits or runtime access were enabled. All 15 review source files were independently fetched anonymously at that public commit and matched byte-for-byte before transfer. The initial transfer attempt was stopped by automatic approval review on a private-payload concern; it was retried only after this public-source verification and then approved. No alternate provider or indirect transfer was used.

The [verbatim public review](../../../../docs/handoffs/energy-infrastructure/reviews/cts-613-9341cc8e-claude.json) returned REQUEST_CHANGES. Its reproductions were static hypotheses; the author subsequently [reproduced all six locally](../../../../docs/handoffs/energy-infrastructure/reviews/cts-613-9341cc8e-reproductions.json) with synthetic Node inputs and an isolated copied fixture tree. The actual source head remained unchanged during reproduction. The review is also posted on [GitHub](https://github.com/jateeter/RealityEngine_Machines/pull/613#pullrequestreview-6591610701).

| Finding | Confirmed old behavior | Correction |
|---|---|---|
| CTS-REV-01 | Informational replies could retain Position/Delivery evidence. | One 2xx-only success predicate is used for evidence and subscription joins. |
| CTS-REV-02 | Nested leap-second instants passed although the selected Date representation cannot represent them. | Shared InstantType excludes seconds 60, affecting all nested uses and schema-only checks. |
| CTS-REV-03 | A correlated cancellation reply could omit a requested ID or supply no outcome. | Every requested artifact must have exactly one explicit outcome, including explicit failures. |
| CTS-REV-04 | Failed Quote replies could outnumber submissions when echoed IDs were absent. | Quote acknowledgement arrays are bounded to one and create counts join the actual submission count regardless of echoed IDs. |
| CTS-REV-05 | A reply could predate the request or reuse its message ID. | Distinct IDs and data-level nondecreasing issue times are required, with zero permitted skew in this profile. |
| CTS-REV-06 | The qualification receipt was not checked against current or historical source. | A gated qualification index selects one current receipt and explicitly superseded historical evidence; current hashes and recorded Git source bytes are verified. |

## Preserved evidence and active verification

The original 110-test receipt remains unchanged and is explicitly HISTORICAL/SUPERSEDED in the [qualification index](../acceptance/tn2387-v004/cts-qualification-index.json). Its original receipt commit and source commit are checked independently. The four original executed source tools are preserved as non-executable `.txt` aliases under `docs/handoffs/energy-infrastructure/executed-source/cts-a15638fc/`, with original SHA-256 values. The other recorded inputs remain available through their immutable public Git source commit.

The [current correction receipt](../acceptance/tn2387-v004/cts-payload-qualification-v004.1-review1.json) binds the new tests and exact current source. The new gate checks every current validator/schema/test input, refuses changed/missing/linked/duplicate paths, checks source-commit ancestry and byte identity, and preserves all no-authority claims. It does not rewrite old results to make them appear to test new code.

All original nine CTS source findings and the prior 1,782-input prepared baseline remain intact. Six code-review findings are separate from those nine local source interpretation decisions. Corrected-head non-author review is required; the original REQUEST_CHANGES report is not automatically converted into approval by author fixes.

## Non-blocking review notes

- Duration joins intentionally compare exact submitted lexical forms. Equivalent alternative spellings fail closed; there is no silent normalization.
- Stream UIDs are sortable identifiers, not time indexes. Consecutive array positions and the common duration determine elapsed time; UID numeric gaps do not introduce temporal gaps. A regression exercises this case.
- Endpoint checks now reject bare query/fragment delimiters and empty userinfo, in addition to actual credentials. No network request is made by endpoint metadata validation.
- ISO identity validation includes special/no-currency/testing/metal codes in the pinned catalog. This does not establish monetary eligibility; live settlement remains deferred and host eligibility policy must be separately reviewed.
- The successor profile now states canonical Z-suffixed UTC millisecond instants and the selected leap-second exclusion explicitly.
- Correlation continues to fail closed when an offer expires before the reply is validated. A late acknowledgement requires accountable host reconciliation, not automatic retry.
- The pin manifest and its parent are now symlink-checked. Receipts expose the pin-manifest digest and whether an operator-supplied expected digest matched. Default trusted-checkout self-consistency is not externally anchored integrity or peer authentication; deployed integration must bind the manifest from the host's trusted configuration.
- Session chronology and summary high/low price relationships remain future market-semantic qualification, not claims of this payload component.
- Correlation is a data join only. Authorization, execution, peer identity, interoperability and admission remain false in validation receipts.

Local reproduction commands use the already available repository dependencies:

```bash
node --test machine_factory/domains/energyInfrastructure/tools/test_cts_payload.mjs
python3 -m unittest discover -s machine_factory/domains/energyInfrastructure/tools -p 'test_tn2387_*.py'
python3 machine_factory/domains/energyInfrastructure/tools/verify_cts_specialist_contract.py
```

No installation, runtime startup/step, broker change, grant, trade, Source write or actuator call occurred. External CTS peer agreement and independent organizational certification remain separate pending gates.
