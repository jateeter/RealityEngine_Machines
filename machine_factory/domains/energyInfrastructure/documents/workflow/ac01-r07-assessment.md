# AC01 R07 protocol and standards applicability review

Status: technical recommendation only; independent disposition pending. R01's conditional nominal owner acceptance remains unchanged. R02–R06 retain their own review dispositions. This review does not add a live specialist binding, protocol stack, certificate or complete-case result.

## Supported profile and delivery architecture

The machine-readable supported-profile inventory separates eleven applicability rows. The actual AC01 utility read uses the project marker AC01UTILITY1, a bounded length-prefixed JSON response, a pinned signed synthetic request and bilateral pinned mTLS on loopback. It is read-only utility intake, with governed actuation on a separate native boundary. It is not an implementation of OASIS EI operations, an MCP tool server or an A2A task endpoint. Transport authentication does not turn a custom frame into a standard wire protocol.

MCP and A2A remain the owner-selected delivery architecture for scoped tool/resource access and correlated specialist tasks. Domain responsibilities include applicability, typed contracts, mappings, authorization, deterministic safety checks and independent end-to-end evidence. Specialist results must still join to actual command ACK and committed plant readback; neither an LLM assertion nor agent task completion constitutes actuation or acceptance.

The baseline policy records owner-confirmed specialist availability but no qualified endpoint/identity bindings. Unmerged specialist work elsewhere is not silently imported into this source baseline or presented as deployed. An actual integration needs pinned identity, capability/profile version, trust evidence, explicit principal/resource scope, request/result correlation, cancellation/timeouts, replay/revocation and uncertain-outcome behavior. No A2A framework selection or MCP bidirectional completion contract is invented by this review.

## OASIS target and obligations

The reviewed public [Energy Interoperation 1.0 OS, 11 June 2014](https://docs.oasis-open.org/energyinterop/ei/v1.0/os/energyinterop-v1.0-os.html), sections 15.1.1, 15.1.3, 15.1.5 and 15.2, permits alternate networking while retaining conformance obligations. A claim needs the version, supported/unsupported operations and errors, artifact restrictions, extensions/departures and actual networking description. Applicable EMIX and WS-Calendar semantics remain required. Selecting another transport is not a semantic waiver. The linked HTML identifies its PDF as authoritative; this review does not replace the retained authoritative artifact baseline.

The target remains alternate interoperation under section 15.1.5, not full section 15.1.2 conformance. AC01 establishes **zero qualified OASIS operations**. Its synthetic five-step utility schedule is not evidence of EiEvent, enrollment, opt/availability, report or market service implementation. The per-operation unsupported-error contract is also unqualified. Calling every EI operation supported or treating project errors as EI error semantics would therefore be incorrect.

If an actual selected peer requires XML/WSDL/SOAP, bind the existing specialist and independently qualify that selected profile. The domain does not need to deliver a general-purpose SOAP parser, WSDL generator or standards toolchain. Existing XML inventories, compilation diagnostics and unresolved artifact/operation findings remain relevant evidence for such an integration; they neither force native stack delivery nor prove conformance. Local acceptance cannot erase a normative discrepancy.

## Semantic and attribute boundaries

ASHRAE 201/FSGIM remains the umbrella energy-asset context where applicable. Supplementary public mappings and functional projections preserve Device/EnergyManager/Meter/Load/Generator context, but normative equivalence remains false. OPC UA DI identity/device facets are preserved without equating their classes automatically to FSGIM or claiming a native OPC UA wire peer.

The reviewed BEDES 2.5 and BuildingSync 2.7.0 subset binds electricity interval quantities and selected electrical attributes. PCC import/export direction is explicitly project-defined; it is not equivalent to BEDES forward/reverse terminology by assumption. Units, signs, scale, precision, quality, epochs, timestamps and boundary identity require explicit checks. Attribute alignment does not certify IEEE/IEC operational protocols. R03/R04's reduced model and metrology limitations still apply; no carbon-intensity result follows without qualified factors.

The existing [ISO 4217](https://www.iso.org/iso-4217-currency-codes.html) context uses pinned current/historical sources, exact identifiers and explicit EI2010 compatibility. Current code lists cannot silently replace a legacy EI namespace. Currency metadata is not evidence that the AC01 power command supports monetary settlement. The [ISO 3166](https://www.iso.org/iso-3166-country-codes.html) context discloses its partial country crosswalk; subdivision/former-country collections are not collected. Country codes must not be used as inferred grid regions, timezones or currencies. Pinned lists are reproducible snapshots, not a claim of automatic currency with maintenance-agency changes.

BACnet/SC behind-meter Sources and governed actuation/readback remain the separate owner-selected provider integration target following the MQTT pattern. This AC01 synthetic SunSpec-style meter path is not a BACnet/SC, MQTT or physical device test. Likewise CTS market semantics and NIST TN2384/TN2387 guidance do not make the utility framing a standardized market serialization or impose a UCEF/HLA reference runtime prerequisite.

## Validation and outstanding qualification

The new audit verifies all 16 engineering-review source pins, the eleven-row inventory and additional source hashes. It invokes the existing integration-scope checker and rejects promoted conformance, agent qualification, admission and native SOAP-toolchain requirements. These are scope-integrity checks, not protocol certification.

All 26 R01–R07 review/auditor tests pass. A further 48 FSGIM, BEDES mapping, currency/country and bounded utility-framing tests pass: 74 tests total. The framing suite uses a wire double and patched TLS checks; no new live TLS, MCP, A2A or OASIS peer session was executed. Package validation is a separate asset-integrity check.

Qualification work remains linked to the existing OASIS W02/W05/W06/W09/W10/W11 workstreams: enumerate applicable operations/artifacts and exact errors; bind an identified specialist; freeze its scoped MCP/A2A and conditional wire contract; test semantic round trips, inheritance, cardinality and identifier versions; exercise adverse/security behavior; and retain an independent peer-to-native ACK/readback trace. The broad historical workstream inventory is not treated as a current live GitHub status query.

Reproduce with `python3 tools/review_ac01_r07.py`, `python3 tools/verify_compliance_scope.py` and unittest discovery for `test_review_ac01_r0*.py` from the domain directory. The report records worksheet, review-input and additional-source hashes. The selected compliance policy remains unchanged.

## Recommendation and conditions

Recommend accepting R07 solely as an accurate statement of the supported synthetic profile and integration-first delivery scope, subject to independent approval:

- R07-C01: label AC01 utility framing as project-specific; claim no EI operation or standard wire qualification without actual supported-operation/error/artifact evidence.
- R07-C02: preserve MCP/A2A specialist integration and conditional peer-required SOAP/WSDL/XML qualification. Require identified, trusted, scoped endpoints and independently checked results; no native general-purpose standards toolchain requirement.
- R07-C03: preserve provisional FSGIM/OPC DI and explicit BEDES/BuildingSync mappings, metrology limits and separate BACnet/MQTT/CTS scopes. No blanket normative or protocol equivalence.
- R07-C04: retain pinned ISO currency/country provenance, edition compatibility and uncovered code classes; prohibit silent code/namespace substitutions and unsupported financial/carbon claims.
- R07-C05: complete the applicable operation, mapping, specialist, adverse and native-join qualifications before any wider standards claim, then require R08 and fresh complete-case evidence before AC01 acceptance.

No independent R07 disposition or certificate is issued. Next is R08 independent evidence/oracle review and reproducible acceptance rerun planning.
