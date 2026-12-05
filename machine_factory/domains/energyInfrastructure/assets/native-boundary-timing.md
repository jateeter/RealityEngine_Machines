# Native command boundary timing

This TEST_ONLY diagnostic extension keeps the original one-second native lease
and command deadline, live owner checks, full package-byte fences, three voters
and required non-voting Rust/Go agreement. Timing never supplies a verdict,
refreshes a lease, retries a pending command or resets a protection latch.

Every package check rereads and SHA-256 hashes current bytes. With sufficient
existing descriptor budget, the fence retains regular-file descriptors and checks
each leaf's current no-follow identity and size before and after pread. Identical
leaf replacement also refuses. Directories and manifest remain checked before
and after the full scan. Byte edits with restored size/mtime still refuse.
Descriptors close with the fence. On a small descriptor budget, fresh opens are
used; resource limits are never changed. No validation result or file bytes are
cached. Controlled local measurements showed repeated package checks around
27 ms before and 19 ms after this change; these are host-specific measurements,
not a latency guarantee or native lease qualification.

Role audits record source-before, voters, each follower and source-after spans.
Native trace entries bound qualification age using the delivery RPC start/end;
these are caller-observed bounds, not exact issuance timestamps from a foreign
runtime clock. Prepared adapters record signed-source acquisition/verification,
relay and native authorization spans. Gateway timing retains the actual local
command deadline separately from its authority logic. Refused commands and owner
failures persist diagnostics before cleanup, including actual decisions and
transaction stages; capability tokens and private keys are excluded.

A missed intended held/crash checkpoint, elapsed lease, changed source or follower
disagreement remains a failed test. The full cumulative run must pass on an exact
head before PR #463 merges or issue #464 closes. Targeted recovery protection
passes cannot substitute for that cumulative receipt. Historical failed runs stay
retained; ambiguous PENDING commands remain quarantined without resubmission.
