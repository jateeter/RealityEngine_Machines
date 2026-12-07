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

Read-only discovery on 6 December found the local OpenClaw health endpoint live,
but the inspected native configuration listed no named agents and its configured
Ollama endpoint at `127.0.0.1:11434` was unavailable. No A2A specialist endpoint or
trusted Agent Card has yet been supplied. Those observations are not a completed
live binding. The new unit suite uses scripted transport responses, not model
inference or actual A2A peers. Full live qualification remains open for both paths.
Formal BSAC cases, domain admission, RAG rights/coverage and required engine parity
remain separate gates; none is promoted by these connectors.
