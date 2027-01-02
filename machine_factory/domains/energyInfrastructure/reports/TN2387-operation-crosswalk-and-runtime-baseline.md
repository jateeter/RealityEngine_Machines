# TN2387-01/02 operation/type crosswalk and prepared runtime baseline

Target: V0.0.4. V0.0.3 remains closed; CI #1267 stays on hold; remaining Mosquitto work stays open. This record completes the selected operation/type inventory and prepares reproducible offline inputs. It does not close source conflicts, qualify CTS interoperability, authorize a live run, or certify the domain.

## Crosswalk coverage

[Operation/type crosswalk](../acceptance/tn2387-v004/cts-operation-type-crosswalk.json), [UML observations and source conflicts](../acceptance/tn2387-v004/cts-uml-type-review.json), and [source hashes](../acceptance/tn2387-v004/standards-source-pins.json) retain exact source spellings and locators. The public authoritative CS01 PDF matches the previously owner-supplied SHA-256. Original documents/images are not redistributed or ingested into RAG.

Coverage: 17 table-listed request/response pairs (14 selected, two deferred RFQ pairs, one abstract subscription pair), three registration interactions delegated to the chosen EI/peer contract, eight asynchronous notification/report types, and 44 attribute tables. Thirty source diagrams were inspected; 38 explicit multiplicities and additional classes/enumerations are recorded. Shared response/ID/time, scaling, currency/country and inheritance/composition rules are linked to the selected binding.

| CTS request | Response | Selection / proposed specialist method |
|---|---|---|
| EiCreateTender | EiCreatedTender | SELECTED / energy.cts.tender.create |
| EiCancelTender | EiCanceledTender | SELECTED / energy.cts.tender.cancel |
| EiCreateTransaction | EiCreatedTransaction | SELECTED / energy.cts.transaction.create |
| EiRequestPosition | EiReplyPosition | SELECTED / energy.cts.position.request |
| EiRequestDelivery | EiReplyDelivery | SELECTED / energy.cts.delivery.request |
| EiCreateRfq | EiCreatedRfq | DEFERRED_REJECT / energy.cts.rfq.create |
| EiCancelRfq | EiCanceledRfq | DEFERRED_REJECT / energy.cts.rfq.cancel |
| EiCreateQuote | EiCreatedQuote | SELECTED / energy.cts.quote.create |
| EiAcceptQuote | EiAcceptedQuote | SELECTED / energy.cts.quote.accept |
| EiCancelQuote | EiCanceledQuote | SELECTED / energy.cts.quote.cancel |
| EiRejectQuote | EiRejectedQuote | SELECTED / energy.cts.quote.reject |
| EiManageSubscription | EiManagedSubscription | ABSTRACT_BASE_NOT_EXPOSED / not exposed |
| EiManage Ticker Subscription Payload | EiManaged Ticker Subscription Payload | SELECTED / energy.cts.ticker.manage |
| EiManage Instrument Data | EiManaged Instrument Data | SELECTED / energy.cts.instrument-data.manage |
| EiManage Market Reference Data | EiManaged Market Reference Data | SELECTED / energy.cts.market-data.manage |
| EiManage Segment Reference Data Payload | EiManaged Segment Reference Data Payload | SELECTED / energy.cts.segment-data.manage |
| EiManage Session Data Payload | EiManaged Session Data Payload | SELECTED / energy.cts.session-data.manage |

The methods are proposed MCP/A2A adapter names, not deployed endpoints or an OASIS-standard binding. Registration response payloads are not invented: CTS leaves the detailed registration exchange outside its message definitions. The abstract Subscription pair cannot be invoked directly. Report delivery is project-defined and authenticated; RFQ tickers and multicast are not selected.

Important type distinctions: a Transaction **contains** a Tender; AcceptQuote extends transaction-creation payloads; the RejectQuote request and response use separate fields although they share a prose table; Position can contain multiple streams while Delivery can contain zero or one stream. Integer quantities/scales/prices use a proposed exact decimal-string binding rather than binary floats. Flexible list limits and peer compatibility require profile review.

## Version comparison and source clarifications

CSD03 has eight fewer current request lookup keys and two legacy keys absent from CS01 (CreateStreamTransaction and DistributeTicker). Quote cancellation response spelling changes from Cancelled to Canceled. These are inventory differences, not an automatic migration algorithm. CSD06 and CS01 have the same 17 table-listed operation pairs and the same factual field/type rows in the 44 selected attribute tables. This does not prove UML, prose, behavior, reference-code, or wire equivalence. No CSD03 implementation was executed.

Nine source clarifications remain OPEN; no silent normalization or conformance waiver is allowed:

| ID | Subject | Finding |
|---|---|---|
| CTS-SRC-01 | InstrumentType.instrumentStart | Table 3-3 labels Instrument Type; resource/instrument UML shows InstantType. |
| CTS-SRC-02 | EiReplyPositionPayload.marketId | Table 7-3 includes Market ID; reply UML omits it. |
| CTS-SRC-03 | MarketReferenceDataType.maximumResourceDuration | Table 13-3 says Duration; UML says Integer. |
| CTS-SRC-04 | ResourceType.resourceAttributes | Table describes optional attributes; UML images differ between 1..n and inherited 0..n. |
| CTS-SRC-05 | TenderIntervalDetail.price/quantity | Tender table uses Long; UML uses Integer. Exact integer codec avoids floating loss but width must be resolved. |
| CTS-SRC-06 | MarketMechanismType | Table 13-1 includes CTS_PRICE_DISTRIBUTION; displayed Segment enum does not. |
| CTS-SRC-07 | EiCreateTransactionPayload.transaction | Table 6-3 spells EiTrancaction Type; UML shows EiTransactionType. |
| CTS-SRC-08 | ResponseDetailType | Some table literals contain spaces; UML literals do not. No automatic literal aliases selected. |
| CTS-SRC-09 | EiCreatedTransactionPayload | Figure repeats EiCreateTransactionPayload header for reply; table identifies created reply. |

Resolution requires a documented selected-peer interpretation, source/TC clarification where necessary, positive/negative vectors, and accountable profile review before any corresponding conformance claim. Existing CTS declarations remain PENDING.

## Runtime preparation and readiness

[Prepared baseline](../acceptance/tn2387-v004/prepared-runtime-baseline.json) records per-file hashes and separate source/layout hashes for 1,582 canonical machines, 187 historical factory clones and one extension candidate. These are separate cohorts, not an approved combined runtime payload. Their declared input/output spans are 20,206, 16,814 and 98,032 cells respectively; these are not proofs of complete bus/clone/PE capacity. All 187 clone names overlap the canonical corpus, so unreviewed co-loading is blocked. Preserve those historical bytes and use the reviewed identity/layout migration before combining them.

[Reproduction recipe](../assets/tn2387-runtime-profile-v004.json) selects one primary Go instance, `RE_FREE_PORTS=true`, simulated assets and a proposed bounded retention/memory budget. None is applied by preparation. Five-voter parity is a separate regression gate. The offline generator never starts/stops/steps a runtime, reads credentials, or changes Sources.

[Read-only observation](../acceptance/tn2387-v004/runtime-observation-summary.json) found instance-discovery unavailable; Go exposed 29 machines with dimension 16,944, and Rust exposed 1,603 with dimension 20,206. These unauthenticated diagnostic GETs do not identify a qualified CTS runtime or establish Source/owner/epoch joins. They are not acceptance evidence.

The preflight must report NOT_READY: selected CTS payload/span, runtime image digests, authenticated Source cohort/epoch, exclusive window, applied configuration and qualified resource budget remain missing. Earlier interrupted measurements remain partial. Runtime reset causes, current collector behavior and migrated layout requalification remain open.

## Reproduction and verification

Check out the `sourceCommits.RealityEngine_Machines` commit in the prepared baseline to reproduce its exact source checkpoint. Use a fresh output path; neither generator overwrites an existing record. Obtain exact CS01/CSD06/CSD03 HTML URLs listed in the source pins and verify their hashes. The crosswalk generator rejects substituted sources. The UML sidecar is a separately authored source-review record, not generated from prose.

Save the final packet’s `preparedAt` value as `ei_prepared_at` before checking out its source checkpoint.

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_tn2387_crosswalk.py --sources /path/to/authorized-source-cache --out /tmp/cts-crosswalk-reproduced.json
python3 machine_factory/domains/energyInfrastructure/tools/prepare_tn2387_baseline.py --as-of "$ei_prepared_at" --out /tmp/tn2387-baseline-reproduced.json
python3 machine_factory/domains/energyInfrastructure/tools/verify_tn2387_crosswalk.py
python3 -m unittest discover -s machine_factory/domains/energyInfrastructure/tools -p 'test_tn2387_*.py'
python3 machine_factory/domains/energyInfrastructure/tools/tn2387_runtime_preflight.py machine_factory/domains/energyInfrastructure/acceptance/tn2387-v004/prepared-runtime-baseline.json --root .
```

The final command intentionally exits 1 for this NOT_READY preparation record. A structurally valid capture still requires authenticated independent review: no preflight output grants authority. Regression tests use isolated synthetic fixtures and do not prove live CTS or MQTT behavior. New tests and the crosswalk integrity verifier are included in the hosted corpus workflow.

Next: resolve the nine source interpretations with the selected specialist contract, finish executable payload schemas/negative vectors, approve the exact identity/layout cohort, bind real image/configuration/Source evidence, then coordinate a fresh execution window. Keep all prior runs and scoped acceptance dispositions intact.

## Historical preparation verification

Refreshing the current V0.0.4 asset inventory exposed a historical verifier assumption: the sealed preparation contract expected its old package to remain the current package. The sealed contract is unchanged. An additive archived-source receipt binds it to recorded commit `949adc026de21e6035590e0ea1b4d1ca36c3752d`; archived mode checks the exact packet, manifest, file set, every original asset hash/size and ancestor relationship. The handoff integrity check explicitly selects that mode. The default signing/execution verifier remains strict against the current package and refuses the old package after these changes; archived verification grants no current authority.
