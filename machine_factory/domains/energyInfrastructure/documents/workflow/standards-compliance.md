# Standards compliance through agent integration

Owner decision, 6 December 2026: energy-infrastructure follows an **integration delivery path**. MCP and A2A are the primary integration interfaces. Existing specialist agents supply standards-specific capabilities, including WSDL and SOAP, when an actual integration requires them. The domain does not deliver a general-purpose standards toolchain. The machine-readable authority is [standards-compliance.json](../../standards-compliance.json).

This decision applies to every standards inventory entry, implementation candidate, CTS declaration, acceptance workstream and release/conformance statement. It supersedes earlier plans that required an in-domain SOAP/WSDL stack. Historical requirements analyses, inventories, probes and failed experiments remain evidence of what was inspected or executed; they do not create current delivery requirements.

## Responsibilities and evidence

The domain owns standard applicability, edition/profile selection, attribute/metric and semantic mappings, typed contracts, authorization, deterministic policy enforcement, independent validation and end-to-end acceptance. It discovers, binds and verifies specialist capabilities rather than recreating their tools. MCP exposes scoped tools/resources; A2A delegates correlated tasks and obtains results. Choosing those interfaces neither deploys them nor establishes compliance.

The owner confirms that suitable specialist agents already exist. No agent identity, endpoint, capability card, MCP tool name or certification has been invented here. Discovery and binding remain pending until concrete identities, versions, supported editions/profiles and trust evidence are recorded. A2A/MCP completion, an agent's self-description or its compliance assertion is not independent acceptance evidence.

For each selected integration, record the exact agent/tool and service identity, contract/schema/profile version, source/provenance and policy hashes, principal/party/resource scope, request/result correlation and actual outcomes. Test required semantics and constraints independently, including unsupported operations, timeouts, cancellation, replay, revocation, uncertain outcomes and recovery. Agent integration must preserve the native authorization gate and observed simulated actuation/readback. Models and delegated agents do not acquire autonomous trading, command or acceptance authority.

## Energy Interop conformance boundary

The selected target is **conformance with alternate interoperation under EI §15.1.5**, subject to a verified and explicitly enumerated supported scope. It is not a current conformance claim. The [OASIS conformance provisions](https://docs.oasis-open.org/energyinterop/ei/v1.0/os/energyinterop-v1.0-os.html) permit alternate networking while requiring that the implementation describe its transport and departures. Applicable XML-artifact and EMIX/WS-Calendar semantics remain obligations; JSON, MCP or A2A is not automatically equivalent to those artifacts.

List supported and unsupported services/operations, required error behavior, schema/artifact mappings, cardinality/optionality restrictions and extensions. Claim only what independent integration evidence establishes. Full-service §15.1.4 conformance, §15.1.2 WSDL interoperability, OpenADR/other named profiles and specialist-tool certifications require separate evidence and are not inferred from this decision.

If a utility or other selected peer needs SOAP/WSDL, integrate the existing specialist agent. Its advertised boundary must still satisfy the chosen wire profile, security and adverse-behavior tests. SOAP/WSDL findings remain relevant to that integration but do not require the domain to manufacture a parser, generator, validator or standalone protocol stack. An integration cannot hide a semantic discrepancy or transfer compliance responsibility to an agent.

## Acceptance and next work

W01–W12 now track applicable requirements and specialist-agent integration. R01 preserves source/rights and profile traceability; R05/R06 retain actual service and market behavior. First discover and pin a specialist's capability and endpoint, then freeze its governed MCP/A2A contract and execute independent positive/adverse integration tests. Preserve the existing hardware-simulation policy, generic-template permission, all 43 acceptance cases and authentic owner review. No case, integration, security assurance, deployment or domain admission is promoted by this documentation change.
