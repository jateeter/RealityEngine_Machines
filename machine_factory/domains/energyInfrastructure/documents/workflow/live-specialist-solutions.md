# Energy specialist integration: A2A and OpenClaw

The owner requested both solutions on 6 December 2026. This supersedes the hold
on preparing specialist behavior and live binding work. It does not assign a
model signing authority, choose one transport exclusively, or approve deployment.
The [agent/model contract](agent-model-integration.md) remains authoritative for
organizational responsibilities. No agent capability or live endpoint is invented.

## Organization and decision rights

| Responsibility | Principal | Permitted result | Authority boundary |
| --- | --- | --- | --- |
| Observation and operating assessment | Operations analyst | Evidence-citing advisory assessment | No Source/vector writes or control |
| Storage dispatch planning | Dispatch planner | Exact decimal kW proposal for assigned asset and observed revision | Cannot approve or sign proposal |
| Approval | Assigned independent operator/reviewer | Exact action/revision approval within delegated scope | Separate identity; no reuse after change |
| Execution and safety | Existing deterministic command gate and simulator actuator | Authorized bounded effect, durable pending receipt | Keys remain outside model context |
| Readback verification | Existing deterministic BACnet readback control | ACK only from fresh matching native observations | Model confidence cannot clear pending intent |
| Explanation and closeout | Assurance analyst | Explanation citing trusted receipts | Cannot manufacture evidence or grant ACK |
| Standards and cyber-risk advice | Existing steward/risk roles | Reviewed source and risk candidates | Not implemented by this storage-specific connector |

The three implemented model behaviors are operations assessment, storage proposal,
and assurance explanation. Independent approval, execution and completion stay in
the existing non-model services. This is bounded storage workflow coverage, not a
claim to complete every energy-specialist behavior.

## Shared task and trust contract

`tools/specialist_behaviors.py` binds a single-use task to a role, an authenticated
principal, an exact evidence hash and a maximum two-minute lifetime. Dispatch
proposals contain only assigned asset, `dispatch_kw`, exact decimal value and kW.
Explanations cite an allowlist of actual evidence references. Extra fields,
self-approval, wrong peers, wrong evidence, stale tasks, duplicate JSON members,
nonfinite values, unknown assets, changed units and range violations fail closed.
Rejected results are not repaired into expected answers or silently retried.

`tools/specialist_adapters.py` requires a reviewed advisory-only capability with
no tools, its hash, an endpoint certificate pin, and an existing Guardian decision
before transport. A capability record is an operator-reviewed binding prerequisite,
not proof that an advertised remote policy is actually enforced. Independently
qualify server-side no-tool policy before activation. The model receives neither
approval/signing credentials nor the gateway credential. Prompts are not access
control. The embedding transport must enforce authenticated endpoint identity.

The supplied HTTPS connector requires verified TLS 1.3 and hostname checking,
pins the certificate before sending a credential, bounds request/response size,
and follows no redirects or retries. CI must supply its canonical profile context
and mTLS identity; arbitrary SSLContext creation alone does not prove full profile
qualification. Private credentials stay in the normal external secrets home.

## A2A solution

The bounded connector sends JSON-RPC `message/send` with `A2A-Version: 1.0`, a
fresh message/correlation identifier, task context and typed data part. This uses
the wire shape in the repository's existing A2A 1.0.1 conformance kit; no newer
upstream-version claim is made. It accepts one typed artifact from a completed,
correlated task. Transport completion yields advisory data, never actuation ACK.

Discover and independently review the concrete specialist Agent Card, skill,
identity and version, then pin them. For deployment through the RealityEngine
A2A/ACS framework, the host must apply its Guardian, frame/continuation extension,
source/document pins and audit contracts. This adapter is not full RE-A2A/ACS
conformance and cannot bypass those host requirements. Unresolved/input-required
or failed A2A tasks remain unresolved; no automatic actuator resubmission follows.

## OpenClaw solution

The connector invokes the existing gateway chat-completions route with
`model: openclaw:<bound-principal>` and a fresh per-task user/session key. The
named agent must have the reviewed advisory-only no-tool policy enforced in its
private runtime configuration. It must not silently fall back to `main` if absent.
One complete textual JSON response passes through the same task validator. Tool
calls, partial responses and multiple answers are rejected. Rejecting a returned
tool call is not a substitute for preventing tool access at the gateway.

The generated energy-storage optimizer currently advertises an **input-analyst**
contract, not this dispatch-proposal contract. Its catalog presence therefore does
not qualify it as a dispatch planner. A reviewed role binding or separately scoped
agent workspace is required; existing ACP completion cells keep their meanings.
No running gateway configuration or shared agent workspace was rewritten here.

## Completion gates and observed blockers

1. Pin named principals, capabilities and trusted endpoints for both adapters;
   map independent operator authority to the existing native command boundary.
2. Qualify canonical TLS/mTLS, Guardian denial, no-tool runtime policy, isolation,
   correlation, cancellation/expiry and model/provider identity on each live route.
3. Obtain actual native BACnet observations; run live analyst/planner; independently
   validate proposal and obtain exact operator authorization. If observations
   change during inference, reject/reobserve/replan rather than carry stale approval.
4. Execute via the existing native gate, then acquire separate fresh BACnet readback.
   Record proposal, decision and original intent/effect/readback hashes. Run live
   assurance explanation only against those actual receipts.
5. Exercise malformed/injected output, unavailable model, foreign/stale evidence,
   unauthorized actuation, lost replies and restart. Require no unauthorized effect
   and no false completion. Preserve failures and distinguish fixtures from live calls.

Endpoint discovery and identity requirements are recorded in
[the endpoint inventory](../../assets/specialist-endpoints.json). The A2A host is
`localLangChainStack`, selected by the current CI A13/A14 decisions; those current
repository decisions supersede older notes leaving framework selection open.
Its configured `http://127.0.0.1:8090/a2a` and Agent Card route were unavailable.
They are discovery candidates, not authenticated TLS bindings.

The OpenClaw gateway health endpoint is live at `127.0.0.1:18789`. The native
configuration has **1,548 agents in `agents.entries`**. The earlier statement
that no named agents existed was incorrect: it inspected `agents.list`, which
this installation does not use. The energy storage optimizer is configured, but
its source contract is input analysis, not WSDL/XML specialization. No explicit
WSDL/SOAP/XML-schema capability was found in the generated agent specifications.
The configured Ollama backend at `127.0.0.1:11434` remains unavailable. Configured
presence does not prove the running gateway loaded the same identity.

`tools/specialist_identity.py` authenticates endpoint/capability pins against an
operator-owned target execution context containing both WSDL and XSD hashes.
It refuses plaintext endpoints, mismatched principals/certificates/capabilities,
and context drift. A2A discovery requires the pinned authenticated Agent Card to
advertise the exact interface and WSDL/XML skills. OpenClaw requires trusted host
inventory evidence; neither `/healthz` nor an answer from `main` establishes a
named specialist. This is an executable binding gate, not a fabricated identity.
The endpoint inventory deliberately leaves unverified pins and specialist names
unset. No global gateway, model or trust configuration was changed.

Formal BSAC cases, domain admission, RAG rights/coverage and required engine parity
remain separate gates; none is promoted by these connectors.

## Native representation decision — 7 December 2026

The owner selected Agent Description with OWL-S as the native representation.
Use a version-pinned local profile: Agent Description identifies the agent and
published interfaces; OWL-S Service/Profile expresses capabilities, Process
expresses inputs, outputs, preconditions and effects, and Grounding references
concrete integration bindings and the selected WSDL/XSD context. Both A2A and
OpenClaw are projections of that same representation. Grounding does not imply
that every transport is directly representable by OWL-S's historical WSDL
mapping: define explicit versioned mappings for A2A/MCP/OpenClaw. This decision
selects representation; the RDF artifacts, mappings and validators remain to be
implemented and tested. Agent Description remains community-group draft work;
OWL-S 1.1 is a W3C Member Submission, not a W3C Recommendation.

Authentication implementation recommendation: reuse the installation
CA and canonical transport policy now. Bind the service certificate to a named
agent principal and pinned description/profile/process/grounding revisions through
a separately reviewed issuer claim. A gateway certificate alone cannot identify
all agents hosted behind it. Consider SPIFFE/SPIRE for attested workload identity
and credential rotation in a later deployment; no SPIRE installation is implied.
Use W3C Verifiable Credentials 2.0 if portable signed capability/assurance claims
are needed, with explicit trusted issuers, evidence hashes, validity, status and
scope. Cryptographic issuer verification does not prove that its claims are true.
Independent operator authorization and native safety/readback checks remain
mandatory. No certification, authority accreditation or live identity qualification
is asserted by this decision.

References: [Agent Description](https://w3c-cg.github.io/ai-agent-protocol/protocol.html),
[OWL-S](https://www.w3.org/submissions/OWL-S/),
[SPIRE attestation](https://spiffe.io/docs/latest/spire-about/spire-concepts/),
[Verifiable Credentials 2.0](https://www.w3.org/TR/vc-data-model-2.0/).


## Required organizational certification — 7 December 2026

The owner requires implemented capability and certification for completion, and
selected **independent organizational certification first**. External accreditation
is not a gate for this stage. `standards-compliance.json`, `acceptance/scope.json`
and `acceptance/specialist-certification-policy.json` record that decision.
The owner appointed `john.teeter@urban.systems`; his owner-supplied public-key
fingerprint is verified and enrolled for the local organizational scheme. No
capability certificate is issued, so certification remains incomplete.

`tools/specialist_certification.py` verifies a bounded SHA-384 signed-envelope
profile using a public key pinned by the independently managed issuer trust
policy. It requires exact principal/scope/capability/representation hashes,
independent reviewer identity, passing representation/identity/live-capability/
wire/authorization/recovery checks, preserved evidence hashes, validity and fresh
signed status. Revoked, expired, untrusted, self-reviewed, changed-scope and test
credentials are rejected. This is a local organizational profile, not an
implemented W3C Verifiable Credential cryptosuite. The embedding release process
must call `completion_status`; it returns incomplete without certificate and status.
Domain admission and specific action approval remain separate even after that
gate passes. All release pipelines are not yet wired to this gate.

Native templates now live in `agent-candidates/wsdl-xml`: an Agent Description
JSON-LD document and OWL-S service/profile/atomic-process/delegated-grounding RDF
for WSDL inspection and XML validation. Both are explicitly unbound and uncertified.
The local grounding extension requires a reviewed mapping to either adapter; it
is not a claim that historical OWL-S WSDL grounding directly specifies A2A.
Structural tests do not establish full RDF/OWL semantics or capability execution.

Certification work steps:

1. Assign an independent organizational certifier and approve its public key,
   certification scheme, scope and revocation/status responsibility. The developer,
   specialist and model cannot approve themselves. Keep issuer private keys outside
   the domain, runtime model and repository.
2. Freeze and review the native representation, grounding mappings, WSDL/XSD closure,
   applicable constraints, capability versions and execution-context hashes.
3. Bind the authenticated A2A and OpenClaw principals. Recover the required runtime
   and perform actual specialist operations using the existing standards-capable
   integrations; do not replace unavailable agents with scripted expected output.
4. Collect positive/adverse live test evidence for both routes, including scope,
   schema/protocol errors, malicious input, stale/revoked identity, changed artifacts,
   policy denial, outages and recovery. Only applicable supported operations can be
   certified; preserve excluded capabilities and residual findings.
5. Independent certifier reviews the exact evidence package and issues the scoped
   signed certificate plus signed current status. Verification of a signature proves
   the issuer assertion, not the underlying truth of tests by itself.
6. Wire the verifier into the actual completion/release path, prove revocation and
   expiry block completion, then seek authentic domain admission. No pre-existing
   BSAC or integrated energy case is automatically promoted.

## Merge integration and pinned compliance baseline

The base standards-compliance policy and its scope verifier remain byte-identical to their reviewed OASIS/AC01 baseline. Native Agent Description/OWL-S representation and owner-selected organizational certification requirements are recorded in `assets/specialist-integration-compliance.json`, backed by `acceptance/specialist-certification-policy.json` and the completion-report gate. This separation preserves historical review/decision hashes; it does not waive certification or make a live binding qualified. The appointed issuer's public-key enrollment does not establish independent assessment, especially given the subsequent author/owner declaration; no certificate is issued.
