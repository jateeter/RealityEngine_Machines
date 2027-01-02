# CTS specialist contract v004 revision 1 and payload schemas

All work targets V0.0.4. V0.0.3 remains closed; CI #1267 remains on hold; remaining Mosquitto work remains open. This is a project payload-contract implementation and local fixture qualification. It does not establish OASIS errata, peer agreement, CTS interoperability, independent certification or domain admission.

## Selected integration and decision status

The [specialist contract](../assets/cts-specialist-contract-v004.1.json) uses the owner-selected MCP/A2A integration path and an [OWL-S local service description](../agent-candidates/cts-specialist/services.owl). It names a logical CTS specialist role, not an appointed authenticated endpoint. Existing advisory and WSDL/XML specialists do not by themselves establish a CTS peer or authorize trading. No live specialist, provider or gateway configuration changed.

The [nine implementation resolutions](../acceptance/tn2387-v004/cts-source-resolutions-v004.1.json) are explicit project choices authorized by the owner's instruction to resolve these discrepancies and implement schemas. The [original findings](../acceptance/tn2387-v004/cts-uml-type-review.json) remain byte-identical. Every external peer must agree to the exact contract/schema pins or fail compatibility; there is no silent conversion, inferred peer assent or claim that these choices correct the normative publication.

| Source finding | Implemented project contract rule |
|---|---|
| CTS-SRC-01 | Instrument starts are canonical UTC millisecond InstantType strings. Reject nested Instrument objects and implicit time coercion. |
| CTS-SRC-02 | Require explicit marketId in Position requests and replies. The reply field is a declared project extension; match it to the request and envelope market. |
| CTS-SRC-03 | Use a fixed-seconds ISO 8601 Duration string, not a unitless integer, for maximumResourceDuration. Reject implicit unit conversion. |
| CTS-SRC-04 | resourceAttributes is optional; when present it is a bounded array of zero to 64 nonempty strings. Null and scalar forms are rejected. |
| CTS-SRC-05 | Encode prices and quantities as canonical decimal strings within signed 64-bit bounds. Quantities in offers are nonnegative; signed net Position/Delivery streams are separate. No floats, leading zeros or negative zero. |
| CTS-SRC-06 | Treat CTS_PRICE_DISTRIBUTION as a known source literal but unsupported in this contract; reject it. Reference metadata admits only MMT_AUCTION, MMT_QUOTE_DRIVEN and MMT_OFF_BOOK for declared target scenarios. This does not replace or qualify the TN2384 clearing algorithm. |
| CTS-SRC-07 | Use the composed EiTransactionType object in transaction payloads. EiTrancaction aliases are not accepted. |
| CTS-SRC-08 | Use the exact closed UML ResponseDetailType literal set. Spaced, case-folded and otherwise normalized aliases are rejected. |
| CTS-SRC-09 | Use a distinct EiCreatedTransactionPayload response, with recipientTransactionId and response. It cannot be labelled or shaped as EiCreateTransactionPayload. |

## Implemented schema and validator

[JSON Schema Draft 2020-12 bundle](../schemas/cts-v004.1-payloads.schema.json) contains 102 definitions and 35 closed envelope variants: request and response payloads for 14 selected operations, plus seven notification/report payloads. Concrete operation, direction, payload type, profile, contract and CS01 edition must agree. The abstract Subscription base cannot be invoked directly. Registration remains delegated to the chosen EI/peer contract. RFQ operations/references/tickers, multi-leg offers, Tender/Quote streams and semantic warrants remain unsupported and are rejected.

The [versioned successor profile](../assets/cts-integration-profile-v004.1.json) records these choices separately from the earlier profile and baseline. All 13 CTS conformance declarations remain PENDING: local schema tests do not establish full facet support or peer conformance.

The [validator](../tools/validate_cts_payload.mjs) reuses the repository's lock-matched Ajv 8.20.0 and ajv-formats dependencies. No local installation was performed. It checks the [exact input pins](../assets/cts-payload-schema-pins-v004.1.json), compiles with strict validation and no coercion/defaults/removal, and rejects linked/substituted schema inputs. A trusted host may additionally bind the pin-manifest SHA-256. Schemas use local references only; no network resolver or general-purpose SOAP/WSDL toolchain is added.

A bounded JSON reader rejects duplicate keys (including escaped aliases), unsafe prototype names, malformed/trailing/nonfinite input, excess bytes, depth and nodes. The CLI bounds file reads and rejects invalid UTF-8. Local semantic checks cover exact IDs and scaling, resource units, positive fixed durations, canonical instants, a caller-supplied clock and bounded message freshness, stream UID order/quantity/containment, homogeneous acknowledgement joins, Quote acceptance joins, and credential-free HTTPS endpoint metadata. Endpoint syntax does not prove transport security. Offer validity, resource intervals and message freshness remain separate clocks; there is no inference of wall-clock actuator performance.

Responses can be checked against an exact host-supplied prior request, including operation, market, country context, message/request correlation and the original request deadline. This is a data join, not authentication. Duplicate validation is allowed as an offline function and creates no operation: durable replay prevention, admission, source identity/epoch, authorization, audit publication, execution and readback remain the host's separate responsibilities. Descriptions are untrusted data and cannot confer authority.

The returned receipt carries exact input, contract and schema hashes. `authorizationGranted`, `operationExecuted`, `peerIdentityVerified`, `interoperabilityQualified` and `domainAdmission` remain false. Missing Delivery/Position observations remain absent rather than becoming fabricated zero values or an ACK.

## Explicit profile restrictions and extensions

- Decimal strings are canonical signed-64-bit integers; offer quantities and scales use narrower nonnegative/positive sets. Price may be negative. This restricts broader abstract Integer implementations.
- Instants use canonical UTC millisecond strings. Durations use fixed seconds with up to millisecond fractions; calendar days/months/years need a separately declared adapter. Signed time offsets are allowed, while interval, product and granularity durations must be positive.
- Collections are bounded at 64, descriptions at 1,024 characters, IDs at 128 characters, a complete JSON message at 65,536 bytes, depth at 32 and nodes at 16,384. The message lifetime is at most 120 seconds. These are project limits, not NIST/CTS limits.
- CreateQuote currently accepts one Quote. CreateTender permits up to 64 distinct submissions. Create acknowledgements use explicit positional arrays with matching lengths and homogeneous success/failure; mixed-result batches are unsupported.
- Submission variants omit market-assigned order/quote IDs, while report/readback variants require them. Failed Quote-create acknowledgement may omit assigned IDs. The exact phase-specific binding requires peer agreement.
- Market reference data serializes Segment descriptors as an explicitly bounded JSON array. This and the extra Position-reply marketId are declared project-binding choices, not silent UML changes.
- Only MMT_AUCTION, MMT_QUOTE_DRIVEN and MMT_OFF_BOOK metadata tags are admitted for the existing target scenarios; none is an implemented/qualified matching service. The TN2384-derived algorithm is not replaced here.
- Current-list ISO 4217 alphabetic currency identities and the available pinned ISO 3166 alpha2 catalog are explicit. Numeric/historical currency forms need a reviewed adapter; country is never inferred from currency. The pinned country catalog is not claimed to cover the complete ISO collection.
- Point-to-point subscriptions are selected. Multicast and automatic permission restoration/reinstatement are not supported. Only the explicitly selected cancellation-on-failure execution instructions are admitted.

## Local verification and evidence

The [manually specified synthetic vectors](../examples/cts-v004.1-payload-fixtures.json) cover every selected request/response and notification, plus common type examples. They are not independently authored peer evidence. Tests include the nine resolution tags, independent BigInt boundary checks, schema/contract tampering, missing evidence, malformed parser inputs, expiry, wrong correlations and attempts to inject authority into every payload.

Run with already available lock-matched repository dependencies:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/build_cts_payload_schemas.py
python3 machine_factory/domains/energyInfrastructure/tools/verify_cts_specialist_contract.py
node --test machine_factory/domains/energyInfrastructure/tools/test_cts_payload.mjs
```

The standalone CLI accepts `--input` and an explicit `--now-ms`; optional `--trusted-request` and `--pins-sha256` bind the local data check. It prints the validation receipt only and never invokes a specialist or market. A synthetic historical validation clock must not be confused with current execution authority.

[Verification receipt](../acceptance/tn2387-v004/cts-payload-qualification-v004.1.json) records tested input hashes, results and limitations. The new verifier/tests are included in the hosted corpus workflow.

## Historical evidence and remaining gates

The original findings, crosswalk, old profile, 1,782-artifact prepared baseline and signed/scoped AC01 evidence are preserved. The earlier baseline still describes its earlier input set; it does not qualify these new schemas. Refresh the execution input pins as a successor before any new live qualification. The current factory integrity inventory is resealed without changing historical execution receipts.

Next: obtain non-author contract/schema review, independently review the CTS peer capability and identity, collect explicit agreement to the exact contract/schema pins, qualify actual MCP/A2A message exchange and then bind the reviewed runtime baseline. Keep the existing independent organizational certification and complete-domain acceptance gates separate. No new live run, registration, grant, trade, Source write, broker change or actuator command occurred.
