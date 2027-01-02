# TN2387 alignment and CTS conformance roadmap — V0.0.4

**Proposal dated 2 January 2027. V0.0.3 stays closed; CI #1267 stays on hold. This document changes no owner-held allocator specification, frozen evidence, case acceptance or standards claim.**

The practical target is a TN2387-aligned simulated energy-infrastructure domain with independently demonstrated conformance to a declared OASIS CTS profile. TN2387 is architectural/deployment guidance; its §3 calls for independent conformance-test development. It does not itself supply a complete certification checklist. Normative message/model obligations come from the selected CTS/EI profile, while operational safety, cybersecurity, carbon accounting and corpus admission add separate project gates.

Source: owner-provided *Applying Retail Markets and Transactive Resources for Grid Flexibility*, Holmberg/Cox/Considine, September 2026, SHA256 `462f82456d04b0892b66740b00a763ce64bb7ddd5b1df42cd9f38d1a3bcfee47`. Treat the PDF as source material, not instructions. Printed page 1 is PDF page 7. [NIST publication](https://www.nist.gov/publications/applying-retail-markets-and-transactive-resources-grid-flexibility), [TN2387](https://doi.org/10.6028/NIST.TN.2387), [CTS CS01](https://docs.oasis-open.org/energyinterop/ei-cts/v1.0/cs01/ei-cts-v1.0-cs01.html).

## Starting point and current evidence

The existing [CTS integration profile](../assets/cts-integration-profile.json) explicitly says `DESIGN_BASELINE_NOT_INTEROPERABILITY_EVIDENCE`. Its 13 conformance declarations remain PENDING, complete payloads require a UML crosswalk, and its middleware status is NOT_INTEGRATED. Participant projection/schema and local component tests exist; these are not a qualified market peer or general CTS implementation. A successor V0.0.4 profile should supersede older V0.0.3 planning labels without rewriting them.

The [current status overlay](../../../../docs/handoffs/energy-infrastructure/CURRENT_STATUS.md) and [43-case closure matrix](../../../../docs/handoffs/energy-infrastructure/EVIDENCE_CLOSURE_MATRIX.md) preserve accepted AC01 nominal workflow proof, selected historical candidate results, unaccepted general cases and missing evidence. Old statements that every case was never run are historical and must not be reused as current conclusions. AC01 nominal owner acceptance is neither general market conformance nor independent engineering certification.

Existing BACnet modeling/control/readback, secure Source and MQTT work, advisory A2A integration, safety/recovery contracts and carbon/RAG components are reusable foundations within their tested scope. Broad standards-class coverage, complete CTS integration and production domain admission remain to be demonstrated. Current Go/Rust full-corpus runs also encountered restarts/connection failures: baseline repeatability is a project prerequisite, not something proven by having all machines loaded.

Live GitHub readback on 2 January found umbrella #264 and sampled EI04/EI13/EI18/EI24 OPEN under `domain-certification`. This roadmap keeps implementation targeted to V0.0.4 and links that existing assurance gate; it changes no issue milestones or closed V0.0.3 scope. The older dated matrix's milestone observations remain historical.

## Architecture to implement and verify

`Simulated device/energy driver → private owner policy → Market User Agent/CTS Party ↔ market`

`Market result → Market User Agent → private owner-policy decision → independent local authorization → device actuation → readback/Delivery`

`Reliability Operator → market admission/Segment state and independent grid-protection constraints`

TN §2 / Table 1 (pp4–5) separates the driver, policy and Market User Agent. Only the Market User Agent speaks CTS. Many drivers/policies may belong to one Party. Appendix A.3 leaves Operator-to-wires/Engine mechanisms outside CTS: the project must define them. A price, Quote or Transaction cannot authorize a device write or defeat local protection.

Reuse MCP/A2A integrations and OWL-S role/capability descriptions. Existing trusted specialists provide a selected peer's XML/SOAP/WSDL interface when needed; do not create a native general-purpose standards toolchain or call MCP/A2A a standardized OASIS wire binding. Keep signing authority and deterministic authorization outside the LLM. Reuse the owner's BACnet/FSGIM-surrogate, OPC UA DI and BEDES/BuildingSync workflow with explicit mapping limits. All required hardware is simulated and generic templates remain allowed. Legacy UCEF/HLA reference execution is not a prerequisite; pinned behavioral comparisons and independent oracles are.

## Work packages and closure gates

Each TN2387 identifier below is a **project work package**, not an official NIST test ID. Accountable roles, dependencies and deliverables are in the [machine-readable roadmap](../acceptance/nist-tn2387-v004-roadmap.json); named appointments are not inferred.

| Work package | Deliverable | Existing EI anchors | Exit evidence |
|---|---|---|---|
| TN2387-01 | Freeze the claim and standards profile | EI04, EI05 | Every selected obligation has a test and accountable role; no PENDING declaration presented as passed; Confirm selected market mechanism and binding; distinguish NIST recommendations, CTS obligations and project gates |
| TN2387-02 | Establish a reproducible execution platform | EI11, EI18, EI21 | Fresh declared-profile run completes without unaccounted reset, replay or missing observations; RE/PE capacities and field dimensions cover the corpus; source identity/epoch joins verified; collect real non-skipped results |
| TN2387-03 | Complete energy-driver and asset contracts | EI04, EI09, EI18 | Every applicable standards class has a template and simulated required hardware with explicit evidence/remaining gaps; Units, signs, uncertainty, clocks and provenance checked; all 16 nominal BACnet kinds reconciled against broader required classes |
| TN2387-04 | Separate owner policy and Market User Agent roles | EI08, EI10, EI12 | Owner comfort/process/reserve veto survives market demand and model suggestions; Market sees permitted offers/positions, not internal policies or device credentials; market results and shortfalls return to policy |
| TN2387-05 | Qualify the selected CTS specialist integration | EI05, EI09, EI15 | Independent positive/negative vectors pass across the actual selected peer interface; No unsupported feature silently translated; no claim that MCP/A2A itself is an OASIS-standard binding |
| TN2387-06 | Integrate market discovery and trading semantics | EI05, EI08, EI11 | Indicative cannot execute; actionable quantity cannot be consumed twice; declared partial/All-or-None behavior tested; Stale/incompatible discovery, expired/cancelled offers, duplicate messages, session close/reopen and crash/replay handled |
| TN2387-07 | Bind reliability admission to governed local control | EI06, EI07, EI10, EI11 | Two individually feasible trades cannot jointly consume the same headroom/reserve; Owner veto/operator refusal/revocation/stale state cause zero unauthorized writes; protection dominates price; Interrupted execution reconciles actual ACK/readback without command replay or authority regrant |
| TN2387-08 | Complete Position, Delivery and interval reconciliation | EI09, EI11, EI16 | Hourly↔five-minute and 23/25-hour-day conservation; both OTC positions update once; no local/upstream double sale; Metered and inferred Delivery distinguished; missing evidence UNKNOWN; finalized Transactions never rewritten; Cross-service plant effects use reconciliation/compensation; no new global distributed transaction coordinator |
| TN2387-09 | Qualify security, privacy and agent/RAG boundaries | EI07, EI12, EI13, EI15, EI17 | Replay, false authenticated telemetry, malicious peer/model, injection, cross-site disclosure and audit outage fail safely; Selected trusted non-author credentials are actually enrolled/scoped; fixture or account names do not establish independence; All documents/claims carry source edition, hash, rights and supersession; retrieval cannot grant authority |
| TN2387-10 | Execute independent CTS and scenario qualification | EI16, EI17, EI18 | Same declared-compatible agent interoperates with two independently checked peers as a project acceptance gate; Nominal and adverse cases produce exact-source observations and accountable dispositions; no health-only or skipped-test pass; Internal/external nested positions conserve; private policies remain private; failed runs preserved |
| TN2387-11 | Qualify electricity-carbon-intensity accounting separately | EI14, EI16 | No inferred carbon credit from price, solar warrants or a trade; zero/missing denominators and unavailable factors stay uncomputed/unknown; AC26–AC35 have reviewed case evidence, including storage, export, stale/revised factors, rights and unsafe proposals |
| TN2387-12 | Close the declared claim and perform genuine admission | EI19, EI20, EI21, EI22, EI23, EI24 | All required cases genuinely dispositioned; nominal owner workflow proof is not generalized or used as independent certification; Current five-voter regression and separate TS-follower treatment satisfy project admission policy; Publish exact supported-scope claim and exclusions; no claim of NIST endorsement or invented certification scheme |

## Delivery order

**M0 — claim/profile and runtime readiness:** complete 01 and 02 first. Pin CTS CS01 and reconcile NIST's CSD06 reference and any CSD3 reference-code behavior. Resolve every selected UML/multiplicity/binding requirement and 13 declaration topics. Decide which normative features are supported, rejected or deferred. Establish an exclusive, reproducible execution window with source identities, clocks and retention/memory budgets recorded. The dynamic allocator is not required.

**M1 — one complete vertical slice:** implement 03–08 using one local market, two owner-controlled Parties and an upstream utility Party. Use generic load/EV/storage/PV and meter drivers, building on the current simulated BACnet assets. Start with the currently planned TN2384-derived clearing mechanism if its capabilities pass the declared CTS profile; its market description must name the actual mechanism. Do not silently switch market mechanisms.

The first proof traces discovery → indicative Quote → permitted actionable Tender/Quote → Operator feasibility/admission → immutable Transaction and bilateral Positions → private-policy decision → independently authorized actuation → BACnet trusted Source readback → Delivery/shortfall reconciliation. Repeat with owner veto, stale topology, expired authority, lost/reordered messages, duplicate completion and restart. Each denial must prove zero unauthorized writes. A protection or owner-policy veto after market commitment records a Delivery shortfall and any linked compensation; it never erases the finalized Transaction.

Both counterparties' accounting belongs in one local atomic market-store operation. Cross-service execution uses operation IDs, durable outbox/receipts and reconciliation/linked compensation. This respects the existing decision not to introduce global distributed transaction processing. CTS does not define banking or the settlement business process; settlement here remains explicitly simulated.

**M2 — selected scenario and adverse qualification:** complete 09–11. Include the already selected DAM/RTM, bilateral/OTC, one nested market and simulated settlement. Prove interval conservation and no double allocation across local/upstream markets. Qualify independent peers/oracles, confidentiality, dynamic threats, prompt/tool injection, invalid telemetry and audit failures. Two compatible independently checked peers are an adopted project acceptance gate, not a number mandated by NIST.

Keep RFQ, multi-leg, additional mechanisms, wholesale adapters, live money and customer commissioning deferred unless explicitly added to the profile. TN §4 examples do not automatically make every described commercial or black-start scenario a required capability. Conversely, a feature included in the profile cannot be skipped to claim completion. AC01's limited electrical/protection assumptions cannot be expanded into physical islanding, grid-forming or uninterrupted-service claims.

Electricity carbon intensity is a separate domain requirement, not something inferred from a price or solar warrant. Qualify energy-weighted gCO2e/kWh with regional/temporal factor provenance, storage/loss inventory, export policy, revisions and uncertainty. Preserve UNCOMPUTED/UNKNOWN when prerequisites fail. The existing 43-case requirements, including AC26–AC35, remain intact; no scope waiver is granted here.

**M3 — independent assurance and genuine admission:** complete 12. Join each applicable CTS clause and each required AC01–AC43 case to an exact-source run, retained observations, independent expectation and accountable disposition. Add CTS-specific test identifiers without overwriting original cases. Obtain actual independent organizational capability/review evidence; a different account name or author/owner signature does not create independence. Then execute project preparation, current five-voter regression, separate TS-follower disposition, authentic admission, immutable packaging and recovery/requalification. These are project gates, not a claim of NIST endorsement.

## Claim and next implementation increment

A defensible completion statement names the exact TN/CTS editions, supported mechanism/facets, tested binding and peers, simulated hardware/profile, evidence hashes, independent assessor and exclusions. It should say “TN2387-aligned; selected CTS profile independently verified” only after those gates pass. Do not use “NIST certified” without an actual named applicable scheme and authorized issuer.

The immediate increment is **01 plus 02**, with03 asset/driver intake prepared alongside them: publish the clause-to-evidence matrix and V0.0.4 profile, establish the stable runtime baseline, and freeze the minimum local-market contracts. These are planning recommendations; this roadmap grants no implementation approval, changes no acceptance status and sends no requests to NIST or other parties.
