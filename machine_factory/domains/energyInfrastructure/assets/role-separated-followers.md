# Role-separated native observation comparison

`tools/role_separated_native.py` composes the exact C++/Lisp/Scala native voter
fanout with separate Rust/Go conformance followers. The voter result must be
three-of-three before either follower is evaluated. A follower cannot repair a
voter disagreement, change the voter result or act as a fourth/fifth vote.
Both followers must independently match the validated native result. A missing,
malformed or differing follower blocks use and durably revokes the writer scope
through the trusted failure hook, then revokes every native member. Revocation
is latched; there is no retry or cached permission fallback.

The command-facing result has only the strict nonoperating native fields;
separate copied audit records preserve the three-voter envelope and both follower
results, explicit role membership, order and failures. Source-package bytes are
fenced before and after comparison. Existing per-owner writer and native follower
source checks remain active. Qualification callbacks are not plant effects.

This first increment defines and unit-tests the composition contract. Live
all-five authenticated observation and shared simulated-plant qualification are
separate work. It does not establish deployed quorum, full follower surface
parity, complete acceptance, standards conformance or domain admission. Frozen
voter transport/fanout implementations and their historical source pins remain
unchanged. No operating API, physical device or live runtime service is changed.
