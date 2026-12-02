# Native validity gate ports

The factory now includes single-owner Lisp and Scala validity gates beside the
existing C++ gate. They operate against the real native PE source stores and RE
classifier, not a reimplementation of the classifier in Python. The Scala port
uses its standalone PE core, compiled from current source with its explicit
cached UUID dependency. These are factory-local adapters; no runtime service,
public ingest API, accepted domain or operating installation is changed.

Every gate begins without a lease. Ingest invalidates the previous lease before
checking epoch/revision, exact binary frame width and source ownership. The
source must have the expected ID/sensor, input region and TTL, with no competing
active source or sensor alias. Successful native sensor ingress records the
accepted value and source stamp with a process-local monotonic issue time.

At use, the gate checks source activity/TTL, unchanged value/stamp, monotonic
clock and unexpired lease, then compares the actual assembled input with the
accepted frame. It recomputes classification in the current RE, checks both
selected and merged eligible output, feeds back the actual perceptual space,
and rechecks validity. An owner callback is checked before evaluation and again
at the callback boundary, followed by another lease/source check. It is a
required trusted in-process predicate, not caller-supplied JSON authentication.
The caller must own and synchronize access to both native cores.

The new `validity` profile of
[run_voter_core_parity.py](../tools/run_voter_core_parity.py) compares 26 named
scenarios and their expected ingest/first-callback/second-callback decisions.
These decision bits are a distinct canonical projection from the earlier
16-cell classification-region comparison. All three native voters and the
oracle must agree. Scenarios cover:

- Prior eligible output followed by fresh zero input (no fresh callback),
  no lease, eligible/HOLD/UNKNOWN, wrong epoch/revision, short/nonbinary input.
- Revocation, exact lease expiry, clock regression, pause/removal and value change.
- Sensor aliases, active overlap and an explicitly configured feedback fold that
  changes the assembled input while the source itself is unchanged.
- Owner denial or loss at use, restart without a restored lease, repeat use
  within a valid lease, fresh recovery after expiry and bad ingress clearing a lease.
- Actual wall-clock sensor TTL expiry while the injected lease clock is held.

Lease boundary cases inject deterministic monotonic clocks; they are not
wall-clock latency benchmarks. TTL expiry uses the native stores' wall clocks.
Positive callbacks increment only a TEST_ONLY counter. Repeated simulation
within a valid lease is intentionally allowed; once-only receipt delivery is a
separate durable ingress contract and is not supplied by this gate.

Run with `--test-only --profile validity`, the explicit roots/jars/Quicklisp/work
directory arguments described in [core parity](voter-core-parity.md), plus
`--scala-pe-uuid` naming the cached dependency matching the standalone PE build
(the checked baseline uses java-uuid-generator 4.3.0). All source, adapter and
explicit dependency inputs are pinned, Scala code origins are checked, and
compiled artifacts/logs stay in the new private work directory. No package
installation or service startup is performed. Failed logs are preserved.

This qualifies bounded native gate decisions only. Epoch/revision equality is
not network authentication. Lisp/Scala still require a real authenticated-owner
bridge that verifies acquisition signatures and durable enrollment/revocation
and binds those results to these gates at use. Signed inbox/delivery-intent
recovery, deployed transport/identity, quorum failure/rejoin, conformance
followers, external actuators and integrated AC43 remain unqualified. No
accepted-domain activation or control permission is granted. All 43 integrated
acceptance cases remain NOT_RUN.
