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
