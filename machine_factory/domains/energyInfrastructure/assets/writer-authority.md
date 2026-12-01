# Durable writer enrollment and revocation

[WriterAuthority](../tools/writer_authority.py) supplies a private, persistent
policy store for the [authenticated ingress owner](authenticated-native-ingress.md).
It is mandatory for new local writer grants: process-only issuance is no longer a
fallback. This is TEST_ONLY enrollment infrastructure, not a production admin API
or an operating authorization.

## Explicit owner workflow

The trusted owner explicitly creates a private authority and records its UUID in
trusted configuration. Normal reopen requires that expected UUID. A missing,
replaced or mismatched database never silently bootstraps new authority. The owner
explicitly enrolls the exact inbox UUID/configuration digest, signing/TLS
certificate pin, epoch and candidate/bridge source pins. Issuance cannot enroll a
writer implicitly. Production authentication of that administrative owner and
protected bootstrap/configuration remain separate work.

A certificate/epoch pair can be enrolled once per authority. Revoked and expired
enrollments cannot be reactivated by recreating an inbox, changing source pins or
restarting a process. A new epoch needs explicit enrollment. Certificate-wide
revocation blocks both current enrollments and future epochs under that key; a
new key requires a new explicit owner decision.

The database is outside the package, in a private owner directory with a private
regular single-link file. Symlinks, unsafe modes, missing files and mismatched
identity fail closed. Enrollment, revocation and certificate blocks use immediate
SQLite transactions and synchronous FULL commits. APIs expose no deletion or
unrevoke operation. A persisted UTC high-water mark rejects clock regression;
observed expiry is recorded terminally. Emergency revocation remains possible
when the clock regresses and records the prior high-water time.

## Consumption-time enforcement

Grants bind the authority and enrollment IDs into their native revision. Every
ingress and native owner check consults current durable enrollment state, with no
cached-positive fallback. Reopened sessions therefore see committed external
revocations. Store busy/missing/corrupt conditions deny rather than restoring a
process-local grant. The native wrapper rechecks its independent monotonic lease
and source validity after the authority callback, so a slow lookup cannot carry
simulation past the deadline.

A failed ingress durably revokes its enrollment and always revokes the local
native gate. If persistence fails, the error is raised and the local gate still
stops; a successful global revocation is not claimed. The owner must retry and
confirm the durable commit. Other processes cannot be promised knowledge of an
uncommitted event. An already executing operation is not remotely cancelled;
consumption is checked at its authority-read/use boundary. The component does not
provide distributed transactions or exactly-once effects.

## Verification and limits

The explicit native/mTLS probe reopens the inbox and authority, constructs a cold
native core, requires a fresh signed sample, then commits revocation through a
different authority handle. The existing native session must refuse use despite
its unchanged in-memory grant. Regrant and same-epoch reenrollment after reopen
are refused. A named slow-owner fixture must invoke zero callbacks after lease
expiry. Unit tests cover certificate blocks, new-epoch enrollment, terminal
expiry, clock regression, source/scope drift, busy/missing/replaced databases,
unsafe permissions and persistence-failure handling.

These commits survive ordinary reopen; no power-fault qualification, malicious
owner/host protection, hardware monotonic counter or privileged database rollback
protection is claimed. An owner able to replace both policy storage and trusted
bootstrap configuration can reset this trust domain; the component does not
pretend otherwise. The hash-pinned source and database are not a certified PKI or
nonrepudiation system. TLS certificate validation/CRLs remain independently
required. Production owner identity, role approvals, authenticated enrollment API,
incident recovery, deployed service contracts and native quorum remain pending.
Operating control stays DENY and all 43 integrated cases remain NOT_RUN.

## Observed local result

The fresh native/mTLS run on clean CPP commit
`5c96591930f7f1c42f2ab96689b44ef7cea8f347` passed. Two original authenticated
simulation callbacks and one callback after restart/fresh signed ingress ran.
External committed revocation then denied the existing restarted session at use.
Regrant after authority reopen, same-epoch reenrollment and durable inbox replay
were refused. A named slow-owner fixture invoked zero callbacks after the lease
expired. The package suite passed 296 Python tests, including 14 authority and 14
ingress tests; 1,604 corpus artifacts remained schema-valid. This is local
simulation evidence, not a deployed-service or admission result.
