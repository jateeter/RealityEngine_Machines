# W05 wire contract and qualification follow-through

The hash-verified source set yields 213 operation/binding lanes: 71 operations across SOAP 1.2, SOAP 1.1 and HTTP. Every operation is declared `in-only`. The derived matrix retains expanded message QNames, source hashes, declared attributes, selected defaults, findings and NOT_QUALIFIED status. Upstream files and earlier evidence remain unchanged.

## Binding rules

The [W3C Adjuncts](https://www.w3.org/TR/wsdl20-adjuncts/) define these selected rules: absent SOAP version means 1.2; absent SOAP 1.2 action has no value. With neither explicit nor binding-default SOAP MEP, assertion **SOAPMEPSelection-2080** requires `in-out`. All 71 source SOAP 1.2 lanes violate that condition. They remain blocked. HTTP defaults here are POST, XML, endpoint address without an invented operation suffix, and empty-body 202 acknowledgment for in-only.

The [SOAP 1.1 binding note](https://www.w3.org/TR/wsdl20-soap11-binding/) separately defaults SOAPAction to the quoted empty string. Its in-only HTTP response is undefined by that note and needs an explicit interoperability profile. Do not copy SOAP 1.2 rules into SOAP 1.1.

[Energy Interop](https://docs.oasis-open.org/energyinterop/ei/v1.0/os/energyinterop-v1.0-os.html) §1.8 describes callback role reversal. The authoritative owner PDF was also checked (printed pp19–20,130). Transport acknowledgment is distinct from completion: a Created/Reply business operation is another one-way invocation, not an EI payload returned inside the original HTTP response. Actual party-role grants and lifecycle semantics still require W07/W08 review.

## Independent grammar diagnostics

An existing local JDK25.0.3 JAXP implementation validates all 11 unmodified WSDL documents against five hash-pinned W3C grammars, including schema-for-schemas and SOAP/HTTP extensions. Four synthetic cases pass their expected outcomes: one valid document and rejection of missing target namespace, invalid component name and missing binding type. The original grammar bytes, including their DTD declarations, are preserved. The parser disables external entity/DTD loading; external schema access is disabled. JVM network attempts were not instrumented. No installation changed.

The first incomplete grammar assembly lacked schema-for-schemas and rejected inline `xs:schema`; that failed attempt is retained privately. The corrected assembly supplies all five grammars. This is grammar evidence, not a claim that every WSDL assertion, inline EI schema, business payload or wire behavior has passed. Existing JDK provenance is pinned; full advisory review remains pending. [Apache Woden's official site](https://ws.apache.org/woden/) reports retirement on 2026-09-24; it is not silently selected as a supported production processor.

## Specific remaining qualification work

1. W04: reconcile the complete Core/Adjuncts assertion set against the supported EI subset; execute independent positive/negative component, fault, MEP and extension assertions. Complete processor/advisory review. Grammar validity alone cannot satisfy this gate.
2. W05 / OF07: review an explicit SOAP 1.2 deployment-profile declaration of request-response MEP for these in-only operations, or an upstream correction. Adjuncts §5.10.4.3 permits that mapping when explicitly selected. Keep any derived deployment WSDL separately identified and hash-pinned; do not change upstream bytes, pretend the default exists, or change operations to in-out. No proposed profile is active or accepted here.
3. W05: freeze SOAP 1.1 acknowledgment behavior, SOAP/HTTP fault and header rules, deployment HTTPS/mTLS endpoints, callback allowlists and party directions. The standard's 33 endpoints declare no addresses. Actual endpoint addresses must be explicitly configured.
4. W07/W08: implement service lifecycle and persistence semantics, with valid complete XML payload fixtures for every required operation. Resolve distribution and pending-event findings. Keep currency, country, units and calendar semantic oracles independent.
5. W09/W10: use independently implemented encoder/decoder peers to execute each advertised lane in both party directions. Retain TLS identities, exact XML, source hashes, acknowledgments, separately delivered callbacks, faults and state transitions. Include wrong QName/action/version/media type, malformed/entity XML, callback denial, replay, restart, loss and cancellation races. Exercise required schema and semantic validation before any governed action.
6. W11/W12: join actual EI ingress to native acceptance, simulated governed actuation/readback and reporting, then submit exact-revision full-conformance evidence for owner acceptance. Physical certification and corpus admission remain separate.

No real EI wire exchanges, business operations, complete WSDL qualification or domain admission are claimed by this step. Selected rule tests and grammar probes are component evidence. The existing 43 integrated acceptance statuses are unchanged.

## Reproduce

```bash
python3 tools/build_oasis_wire_contract.py --catalog-root /private/catalog --catalog-report /private/catalog/report.json
python3 -m unittest discover -s tools -p test_oasis_wire_contract.py
python3 tools/probe_wsdl_grammar.py --java /existing/jdk/bin/java --grammar-root /private/grammars --catalog-root /private/catalog --catalog-report /private/catalog/report.json --output /private/new-probe
```

The grammar driver verifies the five fixed source digests and complete EI source inventory before launching the JDK. Raw standards, diagnostics and extracted prose remain in the task-owned evidence directory. Sanitized results are in `acceptance/oasis-w04-wsdl-grammar.json`; lane facts are in `acceptance/oasis-w05-wire-contract.json`.
