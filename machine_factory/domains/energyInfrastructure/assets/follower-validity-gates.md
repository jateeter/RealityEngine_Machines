# Native follower validity-gate prerequisites

`tools/run_follower_validity.py --test-only` holds both Rust and Go against fresh
C++/Lisp/Scala execution of the same 26-case local validity profile. All three
voters must agree with authored expected decisions before followers are compared.
Followers never vote. The comparison includes ingest acceptance and two local
simulation callback decisions, with remaining output cells zero. Expected
results are withheld from all native probes.

The factory-local Rust/Go gates use their actual native PE sensor APIs, reported
source state, native composition and native RE per-machine output/merged output.
They bind source identity, sensor, region, TTL, value, timestamp, epoch and
configuration revision; reject source aliasing/active overlap and composition
changes; check a monotonic lease and owner before and after native evaluation;
and never restore a lease after gate restart. Revocation is latched. A callback
actually runs only after final checks, with its count checked independently.
The synthetic owner/lease clock is a named test input, not production authority.
Native sensor TTL expiry uses actual elapsed time.

Source archives are clean committed engine snapshots in private work directories.
Two hashed TEST_ONLY access shims are applied only in those copies: they expose
the existing PE router over shared native state (Rust) and set native persistent
OSRE state/fold configuration for the same composition-mutation fixture and
post-evaluation feedback used by the voter probes. The native composition and RE
algorithms remain unchanged. Reports record original archive/commit, shim and
binary hashes. The original runtime checkouts are unchanged. Cached dependencies
are used offline, with task-owned clocks/K-lines and no listeners or installation.

Use the explicit source, cached Scala dependency/UUID, Go, Cargo, Quicklisp and
new external work-directory arguments accepted by `run_follower_classifier.py`.
Raw observations, build logs and reports remain private evidence.

This is a project-local gate prerequisite. It does not authenticate a peer or
receipt, issue an operating grant or plant command, qualify full follower PE
folding/ISRE/OSRE or deployed quorum, promote a follower, complete AC30 or admit
the domain. The full multi-member authenticated command join remains open; the separate
worker profiles below describe bounded transport verification. The existing authenticated three-voter path is unchanged.

## Historical signed-frame scenario replay

`tools/run_shared_frame_validity.py --test-only` reconstructs the ten retained
signed shared-plant frames using external report/inbox SHA256 commitments,
historical signatures, receipts, member delivery and current projection dependency
checks. Each exact reconstructed eligible frame is exercised under thirteen
explicit local source/owner/lease scenarios (130 comparisons). Unique frame IDs
remain distinct from the validated scenario selector, so branches do not depend
on a coincidental frame name. The signed input values are preserved; the local
scenario introduces expiry, pause/removal, owner denial/loss, restart, failed
ingress, revocation or recovery. Results compare actual native callbacks.

The replay uses historical source evidence and synthetic local clock/owner tests.
It does not transport fresh authenticated observations, reauthenticate a peer,
restore permission or issue a plant command. Only the original ten historical
frames have source signatures; the 130 scenario decisions are new test results,
not 130 newly signed observations. The original source report/inbox are unchanged.

## Real monotonic lease prerequisites

`tools/run_follower_realtime.py --test-only` compares live, elapsed expiry, a
second owner check delayed beyond the lease, and fresh recovery in all five
runtimes. A real monotonic provider is polled at every gate clock check. The
one-second lease and 1.05-second waits remain fixed; no deadline is extended.
Callback counts are checked independently. The default 26-case synthetic-clock
profile and signed historical profile retain their explicit scope. Go/Rust gate
logic is shared source for later worker builds; splitting it does not install it
in an accepted engine. These are local owner fixtures, not authenticated ingress.

## Go authenticated worker

`tools/run_authenticated_follower_worker.py --test-only --worker go` builds the
current native worker offline, after fresh three-voter 30-case gate prerequisites.
It uses the engine's own lane TLS client verification (install CA, hostname and
startup CRL), verifies the owner leaf pin and TLS profile before HELLO, and binds
length-bounded sequenced messages to live owner RPC checks. The gate uses actual
monotonic time and checks sample wall age separately. No owner verdict is cached.
The existing signed mTLS meter/inbox/authority workflow tests fresh/held/fresh,
expiry/recovery, durable revocation, signature/replay refusal, owner loss, worker
loss and transport identity/profile negatives. Source-package bytes are fenced
at every owner callback. Old frozen voter-worker source is unchanged.

The live reference is C++ plus one non-voting Go follower; fresh three-voter
prerequisites do not make that live pair a deployed quorum or a three-voter
authenticated comparison. No plant command, promotion, complete acceptance or
admission is performed. Revocation checks at TLS startup do not implement live
session CRL refresh; durable writer revocation is checked at use.

## Rust authenticated worker

The same authenticated follower runner also accepts `--worker rust`. It uses
the native Rust lane TLS client (TLS 1.3, the allowed fallback groups, install
CA, hostname and startup CRL checks), then checks the owner leaf pin before
HELLO. Bounded length-prefixed messages, exact sequenced owner verdicts, actual
monotonic gate timing and separate sample-age checks follow the same profile.
The worker calls the shared native Rust PE/RE gate and never substitutes a
controller verdict for classification. The full package is checked at every
owner callback; original source state is checked again after the probe.

This is separately measured C++/Rust authenticated agreement after fresh
three-voter gate prerequisites. It is not simultaneous authenticated agreement
of all three voters and both followers, a deployed quorum, a plant command,
full follower PE qualification or domain admission. The two independently
verified follower transports still need the shared command/authority join.
