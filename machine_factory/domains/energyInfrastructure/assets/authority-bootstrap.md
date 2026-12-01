# Pinned local administrative bootstrap

[AuthorityBootstrap](../tools/authority_bootstrap.py) adds an explicit local owner
bootstrap and separate admin/scoped-ingress handles around the durable authority.
The authenticated native probe now uses this path for enrollment and ingress.
This is TEST_ONLY local authorization infrastructure, not a deployed remote
administration API or an operating grant.

The owner explicitly provisions an owner-only, read-only bootstrap file outside
the package, records its SHA-256 in separate trusted startup configuration, and
pins the authority UUID and OS owner UID. Ordinary open requires that external
pin; it never creates or discovers a replacement authority. File size, regular-file
status, link count, mode, UID, schema and policy are checked. Missing, changed,
symlinked, unsafe or mismatched bootstrap/authority state fails closed.

The admin handle exposes enrollment, revocation and certificate blocking. A scoped
ingress handle is issued only for an already-authorized exact enrollment. It can
authorize that scope and revoke its own enrollment for fail-closed handling; it
has no enrollment or certificate-blocking API. Scope/enrollment substitution and
cross-writer revocation are denied. Every handle operation revalidates the pinned
bootstrap, so changing its bytes or permissions invalidates existing handles.

These are API capability boundaries within trusted owner code. They do not
sandbox arbitrary Python with access to low-level objects or isolate two programs
sharing the same OS account. A deployed service must keep the admin factory out
of untrusted request dispatch and authenticate its administrator separately. The
startup pin must not be recomputed from the file being opened. Privileged policy
or database rollback, protected remote bootstrapping, administrative PKI/roles and
power-fault qualification remain pending. A matching UUID alone does not prove a
database has not been rolled back. No source/authority is silently re-created.

The native gate still checks its lease after owner I/O. No new network link or
listener is added; the existing mTLS peer and in-process native bridge are reused.
Operating control remains DENY and all 43 integrated cases remain NOT_RUN.

## Observed local result and transport boundary

The fresh native/mTLS probe passed with bootstrap-pin verification and scoped
ingress selected. Durable revocation and source/lease protections remained active.
The package suite passed 305 Python tests, including nine bootstrap capability
cases; 1,604 corpus artifacts remained schema-valid.

Transport evidence applies to the actual mTLS SunSpec peer. The pre-existing
`ObservationInbox.project()` passes a reading to a Node child through stdin;
that separate-process boundary is not qualified as TLS-compliant by this work.
It must be removed or protected and inventoried before AC40 transport acceptance.
The in-process native C ABI adds no further process transport hop. No blanket
end-to-end transport-compliance claim is made.

## Projection transport follow-up

The previously identified reading-to-Node stdin boundary has been replaced by the
[explicit mTLS projection link](projection-tls.md). The inbox no longer has a pipe
fallback. This resolves that selected boundary; it does not assert all-link or
AC40 acceptance.
