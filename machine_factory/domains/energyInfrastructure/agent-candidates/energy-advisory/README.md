# Energy advisory A2A bindings

These are reviewed role templates, not live identities or capability certificates.
The existing localLangChainStack per-assistant registry supplies the runtime;
this package does not introduce another A2A server. OWL-S describes the three
services using project delegated grounding. Native A2A uses JSON-RPC 1.0, not
SOAP/WSDL. The explicit `SDK_V1_TEXT` adapter retains legacy compatibility
without silently switching protocol profiles.

Roles are operations assessment, storage-dispatch proposal, and readback
explanation. Each assistant has `tools: []`. Neither model output nor A2A task
completion authorizes actuation, verifies physical completion, issues a
certificate, or admits the domain. The proposal still requires independent
validation, an independently signed grant, native execution and joined readback.

`tools/bind_advisory_a2a.py register` creates new named assistants on an approved,
mTLS-authenticated, certificate-pinned service. Existing assistants are never
adopted or overwritten. It checks the actual registry configuration and Agent
Card and records their hashes, owner nonce and version. `exercise` rechecks those
identities and runs one real model request per role against synthetic evidence,
without transport retries. Failures and raw responses remain in private,
task-owned runtime directories outside source repositories. Do not commit keys,
raw captures or mutable binding files. Publish sanitized execution provenance
and explicit limitations separately after execution.

Both commands require `--material` (private canonical TLS material JSON), `--ci`
(the CI checkout providing `tls_front.upstream_context`), and a new `--output`
directory. Registration also requires `--base` and the approved server-certificate
SHA-256 `--pin`; exercise requires `--binding-file`. Use Python 3.15 and the
canonical TLS profile. Do not weaken TLS to accommodate an old runtime.

Current status (2026-12-09): all three role identities are bound to the task-owned
mTLS endpoint and each has a validated real-model result. The first three-role
execution passed two roles; assurance returned an empty artifact and was rejected.
A distinct assurance task with explicit synthetic readback evidence passed. The
initial empty-output cause is not established. See `live-qualification.json` for
source/image identities, exact task joins, hashes and limitations. All 45 framework
tests and six live TLS probes passed. No signing, actuation, physical completion,
framed workflow, independent certification or domain admission is established.
Private binding state is retained outside source repositories; the source templates
remain unbound templates. Use `exercise --role assurance-analyst` for a deliberately
selected new assessment; consumed tasks are never resent automatically.
