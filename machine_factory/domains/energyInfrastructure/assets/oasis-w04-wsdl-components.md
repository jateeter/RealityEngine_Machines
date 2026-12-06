# Bounded WSDL component resolution

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

The offline checker resolves the declared EI WSDL subset against hash-verified private source bytes. Execution on the experimental 90-artifact currency-candidate catalog resolved 11 interfaces, 71 interface operations, 33 bindings, 213 binding-operation references and 33 endpoint-binding references. Every interface operation appears explicitly in each associated binding. No endpoint declares a deployment address. No Python network attempts were recorded.

The checker follows QName component identity and interface ownership described in [WSDL 2.0 Core](https://www.w3.org/TR/wsdl20/) sections 2.2, 2.9, 2.11, 2.13 and 2.14. Binding protocol/version/action rules belong to [WSDL 2.0 Adjuncts](https://www.w3.org/TR/wsdl20-adjuncts/) and require separate qualification. Eleven synthetic tests exercise correct resolution and broken references, duplicate components/operations, undeclared prefixes, foreign-interface operations, endpoint interface mismatch, composition refusal and entity refusal.

This is a bounded component-reference checker, not a complete WSDL processor. WSDL import/include and interface inheritance are explicitly refused rather than silently ignored. It does not validate all WSDL XML grammar/assertions, faults, message-exchange patterns, schema validity, SOAP/HTTP actions or default rules, concrete endpoint security, live transport or peer interoperability. Source provenance/rights acceptance and full processor qualification remain open. Existing semantic discrepancies and earlier evidence remain unchanged.

Run from the domain folder with the retained private candidate catalog:

```bash
python3 tools/resolve_wsdl_components.py --catalog-root /private/catalog --catalog-report /private/catalog/report.json
python3 -m unittest discover -s tools -p test_wsdl_components.py
```

Next: independent WSDL processor/assertion qualification and the W05 SOAP/HTTP wire contract, including action/default and callback rules, followed by actual positive/negative peer exchanges. An address absent from the standard must be configured explicitly; never invent an upstream endpoint.
