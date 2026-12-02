# Certificate-pinned projection boundary

[ObservationInbox.project](../tools/observation_inbox.py) no longer sends a reading
to a Node subprocess through stdin. It requires the explicit
[mTLS projection client](../tools/projection_tls.py) and
[bounded Node worker](../tools/projection_worker.mjs). There is no plaintext or
local-CLI fallback. Missing channel, bad identity/profile, changed program pins,
invalid framing or worker loss fails the inbox transaction before consumption.

The owner launches a disposable loopback worker with explicit certificate/key,
CA/CRL, client pin and current CI transport profile. Readings and projections cross
only a mutually authenticated TLS 1.3 socket, with client hostname/chain checks and
bilateral leaf pins. Allowed suites/groups come from the supplied policy, bounded
to supported strong options. Profile and worker/program hashes plus both peer pins
are included in collector configuration scope. Startup port/certificate locators
use private owner files; reading values never use worker stdin/stdout. No retries
or worker-loss fallback is supplied.

The worker serves one bounded length-prefixed JSON projection per connection,
using the same pinned BEDES/SunSpec transformer. Input/output are bounded to 64 KiB,
connections/timeouts are bounded, unsupported input is refused, and the worker has
no write/dispatch endpoint. Program drift is checked against launch-time pins.
Private test certificates and the worker are cleaned by their owning context.

The explicit security probe uses the CI PKI issuer and current transport policy:

```bash
python3 tools/run_projection_tls_probe.py --test-only --ci-root /path/to/RealityEngine_CI
```

It verifies numerical output and refusal of wrong server pin, unapproved/missing/
revoked client certificate, TLS 1.2, nonprofile cipher, plaintext, excessive lengths
and worker loss. Revocation is checked with freshly loaded CRL state; automatic
live CRL reload is not claimed. The authenticated-native probe also reports the
projection link and retains signature, oracle, replay, grant and lease checks.

Unit inbox/signature fixtures now use a named disposable TLS fixture CA; they are
not install-PKI or deployment evidence. Full runtime tests require Python 3.15+
TLS profile controls and compatible Node/OpenSSL. Older runtimes fail closed.

This qualifies the selected isolated TEST_ONLY link, not all process boundaries
or AC40 as a whole. Other diagnostics and deployed-service, administration,
recovery and native-quorum contracts still require their own evidence. Raw
transcripts/keys remain outside source. Operating control stays DENY and all 43
integrated cases remain NOT_RUN.

## Explicit recovery rehearsal

[run_projection_recovery_probe.py](../tools/run_projection_recovery_probe.py)
uses disposable CI-issued certificates, an actual mTLS SunSpec software peer,
a private durable inbox and the Node projection worker. Run it explicitly:

```bash
python3 tools/run_projection_recovery_probe.py --test-only \
  --ci-root /path/to/RealityEngine_CI --localai-root /path/to/localAIStack
```

The probe kills the worker after acquiring a second receipt. Failed consumption
must preserve all watermarks. An explicit restart with the same certificate,
profile and program pins must reopen the existing inbox, consume the exact
pending receipt and refuse replay. Restart does not silently change scope.

Rotation is a separate owner action: stop the worker, revoke its old certificate,
then launch the replacement with fresh CRL state. The changed certificate scope
must refuse the old handle, old configuration and any attempt to rebind the old
inbox to the replacement configuration. A fresh inbox and fresh authenticated
acquisition are required; its ID must differ. Archived inbox bytes must remain
unchanged, and restarting with the revoked worker certificate must fail.
Observations retain UNKNOWN source quality and no native/control authority.

This is bounded recovery evidence for the selected isolated projection path.
It does not qualify a collector/host crash, interrupted database commit,
backup restoration, CA compromise, live revocation reload, expired certificates,
native writer reauthorization, deployment rollback, or integrated AC43. It is
not an automatic recovery service and does not migrate or delete old receipts.

## Collector process crash boundaries

[run_collector_crash_probe.py](../tools/run_collector_crash_probe.py) extends the
rehearsal to the collector itself:

```bash
python3 tools/run_collector_crash_probe.py --test-only \
  --ci-root /path/to/RealityEngine_CI --localai-root /path/to/localAIStack
```

Four separate disposable collector processes run the ordinary inbox `poll` or
`consume` operation. A subprocess-only SQLite connection subclass pauses directly
before `commit()` or immediately after the real commit returns. A private atomic
marker lets the parent send SIGKILL at the selected boundary. No runtime fault
hook, automatic restart or production recovery endpoint is added. Polling uses
actual mTLS SunSpec software-peer bytes; consumption uses the live pinned mTLS
projection worker. Control remains DENY and source quality UNKNOWN.

A fresh handle must observe `(acquired, consumed)` of `(0,0)` for a poll killed
before commit, `(1,0)` after poll commit, `(1,0)` before consumption commit and
`(1,1)` after consumption commit. SQLite integrity must be `ok` in every case.
Uncommitted work can be performed explicitly after recovery; an existing pending
receipt must retain its digest. Once consumption is committed, replay must be
refused even when the collector died before returning an acknowledgement.

This covers process death at commit boundaries for unsigned, held observations.
It does not inject a crash inside SQLite's commit/fsync implementation, simulate
power or disk failure, establish device-level exactly-once acquisition, qualify delivery to a native engine. Backup rollback,
CA compromise, stale admission approvals and integrated AC43 remain unqualified.

## Signed-evidence transaction crash boundaries

The collector crash probe also runs three signed-simulation consumption cases.
A detached ECDSA/SHA-384 sample is bound to the acquired block, pinned meter
certificate, configuration, simulator epoch, sequence and simulated observation
time. A subprocess-only SQL checkpoint pauses immediately after inserting the
proof but before updating the watermark; two further cases pause before and
after transaction commit. The ordinary production inbox code is unchanged.

Recovery must expose zero proofs and consumed watermark zero for the first two
cases, or exactly one proof and watermark one for the committed case. Each
retains its acquired receipt and passes SQLite integrity checking. Correctly
signed stale samples and tampered signatures must be refused without changing
recovery state. Valid pending evidence can then be consumed once; reopening must
refuse replay in every case. The stored evidence envelope and certificate must
match the supplied originals, and the stored proof digest must reproduce.

The probe now has seven SIGKILL scenarios: four unsigned and three signed.
Signed GOOD data is eligible only within the existing synthetic oracle rules;
asset truth remains unqualified, native writes remain absent and control DENY.
This adds signed-proof/watermark process-crash atomicity evidence. It does not
simulate power/disk failure inside commit/fsync, protect against owner rollback
of a whole database, establish native delivery guarantees, or run integrated
AC43. Signed recovery coverage is limited to these three explicit
process-crash checkpoints.
