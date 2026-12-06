# ISO 4217 currency authority and OASIS EI reconciliation

**Current delivery/compliance boundary (owner decision, 2026-12-06):** [MCP/A2A specialist-agent integration](../documents/workflow/standards-compliance.md) governs this document. Standards capabilities, including SOAP/WSDL when required by a selected peer, are integrated through existing specialist agents; a general-purpose standards toolchain is not a domain deliverable. Agent availability is owner-confirmed; concrete binding and compliance remain subject to independent integration evidence. Historical analyses and probes below do not override this boundary.

Owner direction: ISO 4217 governs **all currency representations in energy-infrastructure**. OP24 records that authority. This is a domain-wide identity/value contract and offline component implementation; it does not implement EI/CTS market peers or grant financial/device authority.

## Sources and where the schema search looked

- [ISO's currency-code page](https://www.iso.org/iso-4217-currency-codes.html) identifies ISO 4217:2015 and the SIX maintenance agency. Current codes must follow the maintained standard, rather than treating an old EI enumeration as today's currency authority.
- [SIX's current and historical lists](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html) supply alphabetic/numeric code facts, current minor-unit metadata and historical records. The pinned ListOne publication is 2026-09-17; ListThree is 2026-01-01. They are separate source editions, not a single inferred business-date snapshot. Raw XML stays private; the derived catalog carries code facts and provenance without country/name prose.
- The exact UNECE schema location named by EMIX was tried on both authoritative HTTPS hostnames; both returned403. The official OASIS EMIX csprd04 bundle audit found no currency member. These failures remain retained.
- [The pinned OpenLEADR implementation copy](https://github.com/OpenLEADR/openleadr-python/blob/b7c103bcf9ad29400274833cdd49ffb86fc67657/openleadr/schema/oadr_ISO_ISO3AlphaCurrencyCode_20100407.xsd) declares the required namespace, code-list version2010-04-07 and schema version7.0. The same Git blob occurs in checked 2020 and 2021 history and the current main snapshot. Its original UN/CEFACT permission notice is preserved in the private bytes.
- [Debian's packaging record](https://sources.debian.org/src/python-openleadr-python/0.5.34%2Bdfsg.1-3.1/debian/copyright) excludes the original file; [its generator](https://sources.debian.org/src/python-openleadr-python/0.5.34%2Bdfsg.1-3.1/debian/generate_4217_xsd.py) rebuilds a same-named/same-namespace schema from installed ISO data. That generated alternative is not accepted as the historical source. Filename and namespace alone do not establish edition equivalence.

The historical candidate SHA256 is `db723d782112e1e41ddc43f9e372cf89a08d6a3e22ccd9b6680eefa3da61a910`, Git blob `4065c7699b3d0b7282da868a2ad3574f07fc3639`. It has184 enumeration occurrences representing181 distinct codes; repeated MAD/XPF values are retained in original bytes. No source patch or generated currency replacement was used. Original UNECE byte equality is **not established**. Provenance/rights acceptance remains open; raw schema content is not redistributed or indexed for RAG here.

## Currency identity/value contract

`assets/iso4217-currency-context.json` pins authority and source digests. `tools/currency_context.py` builds/loads the derived catalog and resolves every representation through a selected current or historical list. Current178 distinct records and historical152 distinct records retain source SHA256/publication and partial withdrawal dates. These counts describe pinned records, not a count of currencies legally usable on an arbitrary date.

- Canonical alphabetic identifiers are three uppercase letters; numeric identifiers are three-character strings. Preserve leading zeroes: ALL is008. Symbols, informal names and non-ISO codes are not canonical identifiers.
- Source context is part of identity. Numeric532 is current XCG in the pinned list; historical lookup can be ambiguous and requires further context. Never equate current/historical currencies solely by numeric code.
- Preserve published minor units (for example JPY0, USD2, KWD3). Distinguish NOT_APPLICABLE from NOT_PROVIDED. Never invent a two-decimal default for a historical or special code.
- Monetary values and energy unit prices use exact decimal strings; no binary float, implicit FX conversion, rounding or redenomination. The amount role and unit-price basis are explicit. Minor-unit compatibility is reported, not an imposed settlement policy: a USD/kWh price may legitimately carry more than two fractional digits. Unit semantics and settlement/cash rounding require their own reviewed contracts.
- Current or historical list membership does not establish business-date validity, market eligibility, permissible instruments, settlement rules or spending authority. Registered fund/metal/test/no-currency codes are not automatically authorized for trading.

Reusable JSON schemas define the project currency-identity and monetary-value types; four synthetic examples demonstrate price, amount, refund and historical context. These project types are not claimed to be normative ISO-defined hardware/asset classes. The OP24 class-coverage obligation remains unfulfilled pending the required review.

All currency-bearing quotes, tenders, transactions, reports, deliveries, positions and model proposals must use this authority/context and typed construction when those services are implemented. Existing reviewed code has no active currency-bearing EI market endpoint to retrofit in this increment. No sibling-domain contract is changed here.

## Reconciliation with the EI wire vocabulary

ISO4217 remains the identity authority. EI's pinned2010 schema is an additional **wire compatibility constraint**, not a replacement for maintained ISO identity. USD is present in both vocabularies. Current MRU is absent from the legacy enumeration; historical MRO is present. The helper reports representability without rewriting a currency, converting its amount or silently replacing the schema with a newer list.

Modern currencies outside the declared legacy vocabulary require an explicitly reviewed extension/new binding or source/profile revision. They must not be serialized as another currency or declared fully interoperable merely because ISO recognizes them. W02's distribution/pending-event discrepancies remain separate.

A private, explicitly labeled90-artifact candidate overlay resolves the former missing import and compiles **all four EI XSD entry points** with the approved XSD1.1 candidate. Its11 synthetic component cases pass with no recorded network attempts. This is a compilation experiment using a reviewed implementation-copy candidate. The frozen prior89-artifact inventory remains byte-for-byte unchanged; final source-set acceptance, normative closure, full validator/WSDL qualification and admission remain false. It does not replace earlier failure receipts or promote integrated acceptance cases.

## Reproduction and next acceptance

From the domain folder:

```bash
python3 tools/currency_context.py --current /private/list-one.xml --historical /private/list-three.xml --legacy /private/candidate-currency-original-bytes.xsd
python3 -m unittest discover -s tools -p 'test_currency_context.py' -v
python3 tools/verify_package.py
```

The builder verifies all three raw source digests and exact legacy Git-blob identity. The compiled catalog is pinned independently in the authority context. Updates require an explicit new snapshot, compatibility review and affected regression; historical records are never rewritten to current codes. Full provenance/rights acceptance, business-date/amendment handling and actual EI/CTS peer integration remain required before claiming complete domain support.

W03/W04 are IN_PROGRESS with this recovered candidate and executed compilation. Lack of an original UNECE byte attestation is disclosed; it is not added as a new prerequisite for further bounded tests, since the workplan permits reviewed-provenance sources. Formal provenance/rights disposition and final owner acceptance remain separate.

Actual standalone historical-schema instance tests accept USD/EUR and reject MRU/ZZZ, with no recorded network attempts. This validates selected enumeration behavior, not whole EI message or wire conformance. Current MRU remains a recognized ISO identity in the domain; the bridge reports its legacy-wire incompatibility.
