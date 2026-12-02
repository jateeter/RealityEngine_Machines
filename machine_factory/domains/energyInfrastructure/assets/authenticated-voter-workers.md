# Authenticated native voter workers

The existing Python observation owner now binds verified acquisition and durable
writer authority to factory-local Lisp and Scala workers through
[tls_native_worker.py](../tools/tls_native_worker.py). C++ remains in-process.
[build_voter_workers.py](../tools/build_voter_workers.py) builds current native
source into a private work directory. This is TEST_ONLY local integration, not
an installed service or a domain admission.

The owner retains the security decision: actual mTLS SunSpec acquisition,
detached simulator signature, freshness/oracle checks, durable receipt
consumption, source-pinned writer grant and explicit owner enrollment. The
existing ingress delivery-intent journal commits before consumption and records
acknowledgement only after all required native results return. A worker receives
only the owner's verified projection, not caller-supplied authentication flags.

Each Lisp/Scala process connects to a single ephemeral owner listener using the
CI transport profile. Both sides present install-test-CA certificates and verify
chains; native clients verify the server IP and leaf pin, and the owner verifies
the exact worker leaf pin. TLS 1.3, configured strong suites/groups, startup
scope/token and monotonic command/check sequences are mandatory. CRLs load at
context startup. Known approved group names are canonicalized by case only;
raw negotiation metadata remains in the private diagnostics. Unknown groups
still fail. The measured Lisp link uses X25519MLKEM768; Scala uses the permitted
X25519 fallback. Both negotiate TLS_AES_256_GCM_SHA384.

Observations and owner verdicts cross only bounded length-prefixed JSON over
that pinned mTLS connection. There is no stdin/stdout or plaintext fallback.
Startup files contain paths/scope, not observation frames, and require private
owner directories. Protocol errors close the channel and terminate its owned
worker; there is no automatic replay, reconnect or delivery retry. Every frame
is at most 64 KiB, owner checks are bounded, and each result is type/authority
checked. Worker logs report generic failures instead of dumping payloads.

The native gate requests a live owner verdict before evaluation and again at
use. The owner invokes the actual ingress callback, which rechecks durable
enrollment/revocation, local grant lifetime and source pins. The worker also
checks sample freshness using its local wall clock and its process-local lease.
A successful callback result requires at least two positive live owner checks;
a denied check cannot be overridden by a later positive result. No lease or
callback state is restored at worker startup. The owner/worker code is trusted;
this is not a sandbox against arbitrary code running as the owner.

The explicit probe runs signed GOOD/HOLD/GOOD through the real C++, Lisp and
Scala gates under all-required result agreement, then verifies expiry, fresh
recovery and external durable revocation. Each remote worker additionally tests
signature tampering, replay, actual owner revocation at the second use check,
process loss, wrong server pin and a revoked worker certificate. Named Python
adversarial peers separately test the owner's exact listener against another
CA-issued leaf, absent client certificate, TLS 1.2, AES-128 and plaintext.
Those listener fixtures are distinct from the actual native client tests.
Consumed uncertainty remains PENDING and revokes enrollment; pre-consumption
signature refusal does not advance consumption or call the native gate.

Run [run_authenticated_voter_workers.py](../tools/run_authenticated_voter_workers.py)
with `--test-only`, explicit `--cpp-root`, `--lsp-root`, `--scala-root`, `--ci-root`,
`--localai-root`, cached Scala compiler/library/reflect/dependency/PE-UUID jars,
`--quicklisp`, and a new private `--work-dir` outside source repositories. The
builder first verifies the 26-case native gate prerequisite. Compiled artifacts,
CA material, logs, transport diagnostics and the detailed report stay outside
source. There is no package installation or existing-service mutation.

This advances authenticated local three-runtime fanout. It does not qualify
remote administration/enrollment, distributed clock synchronization, automatic
live CRL reload, crash recovery of a deployed owner, quorum failover/rejoin,
external actuators, conformance followers or integrated AC43. A CA revocation
file alone does not invalidate an already open TLS session: the owner must
revoke the corresponding durable authority and close/rotate that channel.
No operating gateway or accepted-domain source activation is supplied. All 43
integrated acceptance cases remain NOT_RUN and control stays DENY.
