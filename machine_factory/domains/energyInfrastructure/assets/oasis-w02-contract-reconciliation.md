# W02: distribution and pending-event contract reconciliation

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

Current target: EI 1.0 OS (11 June 2014), alternate interoperation §15.1.5 through MCP/A2A specialist integration; retained matrix was derived during the earlier §15.1.2 review. Tracking: [W02 #473](https://github.com/jateeter/RealityEngine_Machines/issues/473). This is a documented local interpretation and executable structural matrix, **not an upstream correction, wire qualification, or owner acceptance**.

## Source basis

The owner-supplied authoritative PDF matches SHA256 `8e72d011e7fd9ba9b35a997b455843e48a0417a46602262e50f209671d2b1cd1`. Its 147 pages were extracted privately with existing macOS PDFKit. Pages 82, 98 and 101–103 were compared with the unchanged, hash-pinned Quote, Tender and Event WSDL and EiPayloads/EIClasses schemas. No standard text or raw committee page is redistributed here. The source/extraction and actual HTTPS committee-snapshot digests are retained in `acceptance/oasis-w02-source-verification.json`.

Official historical records [ENERGYINTEROP-493](https://issues.oasis-open.org/browse/ENERGYINTEROP-493), [600](https://issues.oasis-open.org/browse/ENERGYINTEROP-600) and [635](https://issues.oasis-open.org/browse/ENERGYINTEROP-635) were retrieved successfully over HTTPS. Their closed/fixed dispositions refer to wd33/wd34, before the pinned OS. They support the historical intent of distribution and pending-event interactions. They do not establish a post-OS erratum that repairs these WSDL files. No applicable post-OS correction was verified in this bounded review; this is not proof that no correction exists. No upstream communication was sent.

## Exact selected operation-to-payload matrix

Prefixes below abbreviate expanded QNames retained in the JSON matrix. All seven rows have three binding alternatives declared in their service documents: SOAP default, explicit SOAP 1.1 and HTTP. These are **21 planned qualification lanes, all NOT_RUN**. Optional-binding support must be dispositioned before advertising endpoints.

| Operation | Prose-associated inline message/type | Actual WSDL input | Disposition |
| --- | --- | --- | --- |
| DistributeQuote | eiDistributeQuote / EiDistributeQuoteType | No interface operation | Prose Table 7-3 and message declaration exist; no corresponding operation in the three bindings. |
| DistributeTender | eiDistributeTender / EiDistributeTenderType | No interface operation | Prose Table 7-2 and message declaration exist; no corresponding operation in the three bindings. |
| RequestPendingEvent | eiRequestPendingEvent / EiRequestPendingEventType | eiRequestEvent / EiRequestEventType | Distinct QNames; direct field sequences/cardinalities match. Structural equality does not establish semantic equivalence. |
| ReplyPendingEvent | eiReplyPendingEvent / EiReplyPendingEventType | eiReplyEvent / EiReplyEventType | Materially different payloads: qualified IDs versus full events and party identifiers. |
| RequestEvent | eiRequestEvent / EiRequestEventType | Same | Aligned declaration control; semantics/peer execution still unqualified. |
| ReplyEvent | eiReplyEvent / EiReplyEventType | Same | Aligned declaration control; semantics/peer execution still unqualified. |
| DistributeEvent | eiDistributeEvent / EiDistributeEventType | Same | Existing one-way distribution control; not a substitute for missing Quote/Tender operations. |

The JSON stores full QNames, source paths, actual binding names, message patterns and exact direct-field min/max cardinalities. The generator rechecks every private source digest against the official archive audit and complete retained artifact map before deriving these rows. Its structural projection does not evaluate XSD substitution groups, full type/value constraints, inheritance or schema composition.

## Engineering interpretation

1. **Distribution is an outstanding full-conformance obligation.** The final prose and schemas agree on the semantic capability, but the inspected WSDL lacks the corresponding Quote/Tender interface operations. Do not count 71 declarations as complete normative service coverage. Do not substitute Create/Created: that changes the application response contract. Transport acknowledgment remains separate from a business response.
2. **Request-side reuse is not sufficient grounds for a semantic repair.** The two request types have the same direct field shape, but their element/type identities and documentation differ. Record the alias discrepancy without rewriting either artifact.
3. **Reply-side reuse loses the compact-reply contract.** The dedicated reply type contains eiResponse (1..1) and qualifiedEventID (0..unbounded). The actual WSDL-selected ordinary reply contains eiResponse, venID and vtnID (each 1..1), plus eiEvent (0..unbounded). Full-event replies cannot silently be labeled compact pending replies.
4. **Do not invent a mandatory schema field.** QualifiedEventIDType requires eventID but permits modificationNumber (0..1). The prose describes revision comparison. A missing revision must remain unknown; the implementation must not invent the latest revision or authorize a stale action from it. The eventual reconciliation policy must explicitly handle missing revisions.
5. **Do not infer a future-only query from the operation name.** Final §9.2 describes the compact versus full reply distinction; Table 9-2 and request filters govern selection. Earlier committee proposals or schema comments must not replace the final filter semantics. Any resulting ambiguity remains a separate semantic-review item.
6. **Hold normative claims and ambiguous implementations.** There is no approved normative repair in this increment. Preserve upstream bytes and maintain OF03/OF04 as OPEN. Future experiment-only bindings or compatibility aliases must be separately declared and must not promote full conformance. This document defines that implementation policy; it does not install a runtime handler or alter existing project dispatch.

Owner acceptance cannot turn an unresolved mismatch into satisfied normative coverage. A later disposition must identify applicable official errata, a defensible compatible interpretation, or an explicitly different conformance target approved by the owner. The earlier full-EI target is superseded by the owner-selected integration boundary; applicable semantic discrepancies and honest unsupported-operation reporting remain required.

## Test matrix and evidence boundaries

Executed component assertions independently check the actual distribution field distinctions, request QName/shape difference, full-versus-compact reply structure, optional modification number, aligned controls and refusal to fabricate wire evidence. These are metadata/structural tests, not schema-valid XML fixtures or real peer exchanges.

The 21 planned operation/binding lanes require actual independent peers after source closure and validator qualification. Each lane must exercise QName/action agreement, transport-versus-business acknowledgment and required fields. The discrepancy rows additionally require missing-operation behavior, wrong-type refusal and explicit profile interpretation. Compact replies must test empty sets, multiple IDs, omitted revision, differing revisions, request filters, ordering and reply limits; current-state reconstruction and inferred cancellation require the broader W07 lifecycle tests. No wire lane is marked passed by this matrix.

## Compiler prerequisite refinement

The authoritative PDF p14 lists XSD 1.1 as a normative reference. W04 must therefore assess and qualify a supported processor's XSD 1.1 capability and its resolver, rather than infer adequacy from the existing libxml 2.9.13 experiment. This is an additional qualification requirement, not proof that XSD 1.1 alone will resolve import failures. The missing UNECE schema remains an independent blocker. No processor installation changed.

## Reproduction

From the domain directory:

```bash
python3 tools/reconcile_oasis_contract.py --catalog-root /absolute/private/catalog --catalog-report /absolute/private/catalog/report.json
python3 tools/reconcile_oasis_contract.py
python3 -m unittest discover -s tools -p 'test_oasis*.py' -v
python3 tools/verify_package.py
```

Full W02 clause coverage, OF03/OF04 closure, service implementation, owner acceptance, all 43 complete acceptance dispositions and domain admission remain unchanged.
