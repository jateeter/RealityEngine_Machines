# OASIS EI specialist-agent integration review

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

Target: Energy Interoperation 1.0 OS (11 June 2014), alternate interoperation under §15.1.5 through governed MCP/A2A integrations. Supported scope and conformance remain unverified. Milestone: release-v0.0.4. Approval authority: owner acceptance.

## Executed review

The source baseline is Machines `cb46bb09c2a03e44e60ef53fb2205f19caf6c644`. `acceptance/oasis-review-baseline.json` pins affected sibling checkout revisions, reviewed implementation files, authoritative archive identity and the retained AC01 evidence index. These are observed inputs, not a claim that all siblings are deployed at those revisions.

`tools/inventory_oasis_wire.py` reads a private, digest-checked catalog without fetching imports. Its retained execution covers 89 artifacts, 11 WSDL service documents, 71 interface-operation declarations, 33 bindings/endpoints and 510 global XML declarations from official artifacts. It checks 2,445 global symbol definitions and 5,015 QName references across the available graph. The inventory records declared message patterns, actual input QNames, bindings and unsupported review status; it does not compile schemas or execute a protocol peer. Counts are declarations, not normative coverage denominators. Prose reconciliation is still pending.

Fresh acquisition requests to both authoritative UNECE HTTPS hostnames returned HTTP 403 for the exact 20100407 currency schema. Their response hashes are recorded in `acceptance/oasis-review-acquisition.json`; raw error bodies remain private. No newer currency edition, stub or replacement schema was introduced.

A newly materialized catalog and actual offline compiler diagnostics are recorded in `acceptance/oasis-review-compilation.json`. EIClasses, EiEnrollment and EiPayloads fail compilation (exit 5). The calendar extension compiles and rejects a deliberately invalid probe (exit 3). This differentiates schema compilation from instance validation; none of these probes establishes validator qualification. The system libxml 2.9.13 validator remains an unqualified diagnostic tool. A more recent supported validator still needs selection, provenance and qualification before runtime use. No installation change was made.

The QName inspection finds exactly one unresolved type (the missing currency type), no duplicate global definitions and no invalid schema QNames in the available inventory. This does not contradict the compiler's duplicate/import-loader diagnostics: a symbol inventory is not an XSD processor and cannot establish legal schema composition.

## Qualification-blocking findings

- **OF01:** missing exact currency dependency and pending source-rights review.
- **OF02:** unresolved compiler/catalog behavior and unqualified validator.
- **OF03:** Quote/Tender declare distribution message elements without corresponding interface operations.
- **OF04:** RequestPendingEvent/ReplyPendingEvent point to ordinary event payloads; dedicated pending-event message declarations are unused.
- **OF05:** existing utility framing and policy projection are project components, not complete EI service peers.
- **OF06:** authentic owner acceptance of a qualified revision is pending.

Upstream bytes remain unchanged. OF03/OF04 require a documented standards interpretation or applicable official errata before claiming full support. Local patching, aliasing a new business operation, or owner risk acceptance alone cannot erase a normative discrepancy. No communication to OASIS or another party has been sent.

## Worksteps and completion evidence

| Step | Task | Dependencies | Current status |
| --- | --- | --- | --- |
| W01 | [Freeze the review baseline](https://github.com/jateeter/RealityEngine_Machines/issues/472) | None | IN_PROGRESS |
| W02 | [Map applicable requirements to integrated capabilities](https://github.com/jateeter/RealityEngine_Machines/issues/473) | W01 | IN_PROGRESS |
| W03 | [Close applicable source and integration dependencies](https://github.com/jateeter/RealityEngine_Machines/issues/416) | W02 | IN_PROGRESS |
| W04 | [Verify specialist XML/WSDL validation integration](https://github.com/jateeter/RealityEngine_Machines/issues/474) | W03 | IN_PROGRESS |
| W05 | [Specify MCP/A2A contracts and conditional wire integrations](https://github.com/jateeter/RealityEngine_Machines/issues/475) | W04 | NOT_STARTED |
| W06 | [Review semantic mappings](https://github.com/jateeter/RealityEngine_Machines/issues/476) | W02 | IN_PROGRESS |
| W07 | [Integrate participation and event capabilities](https://github.com/jateeter/RealityEngine_Machines/issues/477) | W05, W06 | NOT_STARTED |
| W08 | [Integrate market and reporting capabilities](https://github.com/jateeter/RealityEngine_Machines/issues/478) | W05, W06 | NOT_STARTED |
| W09 | [Review security and failure behavior](https://github.com/jateeter/RealityEngine_Machines/issues/479) | W02 | NOT_STARTED |
| W10 | [Demonstrate independent specialist-agent interoperability](https://github.com/jateeter/RealityEngine_Machines/issues/480) | W07, W08, W09 | NOT_STARTED |
| W11 | [Join agent integrations to native acceptance](https://github.com/jateeter/RealityEngine_Machines/issues/481) | W10 | NOT_STARTED |
| W12 | [Review and accept exact integration release candidate](https://github.com/jateeter/RealityEngine_Machines/issues/482) | W11 | NOT_STARTED |

The executable workplan is `acceptance/oasis-engineering-review.json`. Existing R01/EI04/EI05 remain open; W03 reuses #416. Each task requires source PRs, independent expected results, actual outputs and retained adverse evidence before closure. Named assignees and completion dates are not fabricated.

W01/W02 have a published baseline and artifact matrix but remain in progress: authentic review and clause-by-clause prose coverage are incomplete. W03/W04 now require applicable source and specialist-integration evidence; prior tooling diagnostics remain retained component evidence. The service, security, independent-peer and full native joins are not claimed to have run. All 43 integrated acceptance dispositions remain unchanged.

## Reproduction

Run from the domain folder:

```bash
python3 tools/inventory_oasis_wire.py --catalog-root /absolute/private/catalog --catalog-report /absolute/private/catalog/report.json
python3 tools/diagnose_oasis_schema.py --catalog-root /absolute/private/catalog --catalog-report /absolute/private/catalog/report.json --output /absolute/private/new-diagnostics
python3 tools/verify_oasis_review.py
python3 -m unittest discover -s tools -p 'test_oasis*.py' -v
python3 tools/verify_package.py
```

The inventory requires the exact source hashes, complete official artifact set and bounded regular files. Tests exercise scoped QNames, the implicit XML namespace, missing types, duplicate symbols, unmapped messages, digest tampering, traversal, symlinks and DTD refusal. Package checks verify the published matrix and initial-review claims; passing them does not grant wire qualification.

Current qualification requires independently verified supported services, artifact/semantic mappings and governed MCP/A2A integration, deployment-security tests and native acceptance joins. SOAP/WSDL peer qualification is conditional on the selected specialist integration. HTTP binding identifiers in the artifacts are not permission for plaintext deployment: actual endpoint transport remains HTTPS/mTLS. SOAP 1.2, SOAP 1.1 and HTTP alternatives must be explicitly dispositioned against WSDL and normative requirements; do not infer that every optional binding is mandatory, or advertise an untested binding.

Owner acceptance is the final review authority. CTS CS01 has its own semantic/facet declarations and no standardized serialization in the pinned edition; this review does not recast it as an official conformance test suite. Carbon accounting, physical certification and production domain admission remain separate. Required hardware stays simulated, generic templates remain allowed and UCEF/HLA is not a prerequisite.

## Calendar clarification

[The W06 calendar crosswalk](oasis-calendar-crosswalk.md) compares the IETF iCalendar/xCal foundation, EI streams, OpenADR 2.0 profiles and OpenADE/ESPI measurement intervals. It specifies ten conversion/semantic test groups; no bridge or profile qualification is asserted.

## W02 contract reconciliation

[The distribution/pending-event review](oasis-w02-contract-reconciliation.md) compares authoritative PDF clauses, schema field cardinalities, actual WSDL inputs and retained historical committee dispositions. Seven rows cover 21 planned, unexecuted binding lanes. OF03/OF04 remain OPEN; W04 now explicitly assesses the normative XSD 1.1 reference.

## W04 validator candidate

[The XSD 1.1 assessment](oasis-w04-validator-assessment.md) pins a candidate and prepares a bounded offline resolver/probe. Twelve boundary tests and eleven actual synthetic XSD 1.1 cases pass after approved isolated installation. The calendar extension compiles; the other three entry points stop at the exact missing UNECE currency import. No full validator or WSDL qualification is promoted.

## ISO4217 and recovered currency candidate

[The owner-selected currency authority/reconciliation](iso4217-currency-reconciliation.md) adds OP24, pinned SIX code facts, exact decimal value contracts and explicit EI2010 compatibility. A historical implementation copy enables a separate90-artifact experimental catalog to compile all four entry points. The accepted89-artifact baseline and full qualification/admission statuses remain unchanged.
