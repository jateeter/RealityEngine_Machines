# Durable observation inbox

The [inbox](../tools/observation_inbox.py) adds a private, durable acquisition and
consumption boundary around the existing authenticated SunSpec software peer.
Only poll() inserts readings: it calls the real TLS client with the configured
server-certificate pin. Consumers supply a stored sequence number, never their
own reading or a boolean claim that transport was authenticated. The selected
PCC Meter, source identity, projection hash, electrical binding/model/audit pins
and relevant adapter source hashes are bound into the configuration fingerprint.
The source identity still denotes the configured synthetic fixture, not an
independently established physical device identity.

Each explicit new inbox has a persistent UUID and a monotonically increasing
local sequence, distinct from the Modbus transaction identifier. A private SQLite
database holds the received bytes, observed transport properties, acquisition
time, configuration fingerprint and consistency digest. Stored peer pins,
transport properties, read-window identity, sequence continuity and basic model
headers are checked on every open/use. Configuration/source drift refuses reopen;
there is no automatic migration or reseeding. Certificate rotation requires an
explicitly reviewed new configuration/store, not an input-supplied override.

## Local commit and replay rules

SQLite FULL-synchronous transactions commit acquisitions and consumption
watermarks. A consumer must request exactly the next acquired sequence; duplicates,
missing receipts and out-of-order requests fail. Concurrent writers fail without
retry. The inbox is bounded to 100 acquisitions; a full inbox refuses before any
network call and does not silently discard history. Only owned mode-0700 external
directories and mode-0600 private regular database files are accepted; symlinked
or multiply linked database files are rejected. No store is committed in source.

The BEDES adapter validates stored bytes and metadata before consumption commits.
A failed decoder or invalid clock does not advance the watermark. A successful
held result does consume its receipt, so it cannot be presented again as new.
A crash before commit rolls back; a lost response after commit leaves the receipt
consumed. This is **local at-most-once consumption**, not exactly-once downstream
Source delivery. There is no downstream write, outbox or delivery-recovery claim.
Explicitly authorized archival, migration and recovery remain future work.

Stored digests are consistency checks, not signatures or tamper resistance.
Private storage assumes the local owner is trusted. An owner or privileged actor
can restore an older database or rewrite/re-hash history; no external rollback
anchor or authenticated append-only log is supplied. Local replay protection
applies within the retained inbox history, not across an owner-created new store.

## Time and quality remain unqualified

The selected Modbus window contains no authenticated device clock, sequence,
calibration or quality status. Acquisition time is the collector's local UTC
receipt time. The wrapper explicitly reports COLLECTOR_RECEIPT_NOT_DEVICE_OBSERVATION
and LOCAL_UNQUALIFIED; the electrical adapter uses that collector timestamp for
its local age check. Clock regressions are rejected, but correct UTC synchronization
or fresh device sampling is not proven. A compromised authenticated peer can
repeat old register values over a new valid poll; this is not detected as device
replay. Identical register values from successive polls remain distinct collector
acquisitions, rather than being treated as a device sequence.

Authenticated TLS and a matching configured asset do not establish measurement
truth. The default unattested inbox assigns quality UNKNOWN, preserving raw decoded points but
holding numeric usable values. BEDES sourceAuthenticated remains false. The
outer collectorAcquisitionBound field reports only the trusted collector path
and local configuration match, not physical truth or cryptographic storage
attestation. No operating command, native Source write or runtime DI node is
created; control remains DENY. Qualification of asset identity, time confidence,
calibration/uncertainty, topology revisions and intended native Source regions
remains pending.

## Verification and reproduction

The local 2026-11-30 [live probe](../tools/run_observation_inbox_probe.py) acquired
two actual SunSpec/MBAP polls under TLSv1.3 / TLS_AES_256_GCM_SHA384 /
X25519MLKEM768 using disposable CA material and the existing peer transport link.
It refused out-of-order consumption and replay after reopen. Both receipts
remained held for unknown sensor quality. Pure tests additionally cover process
death on both sides of commit, response loss, source/config drift, malformed
stored receipts, wrong peer pins, decoder failure, clock regression, expiry,
private-file rules and capacity. The tests do not claim integrated acceptance.

From the Machines repository root, with Python 3.15+ and installed dependencies:

```bash
python3 -m unittest discover \
  -s machine_factory/domains/energyInfrastructure/tools -p test_observation_inbox.py
python3 machine_factory/domains/energyInfrastructure/tools/run_observation_inbox_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack
```

The live probe uses an OS-assigned loopback port and disposable certificates
through the authoritative CI PKI and localAI lane TLS helpers. It reuses the
existing test-only SunSpec transport link; no new network route, installed trust
or running service is changed. This advances EI09/EI11/EI15 preparation. All 43
integrated cases remain NOT_RUN and domain admission remains unperformed.

The explicit [signed simulator mode](signed-simulator-observations.md) now adds
detached simulation-authority statements and a retained source sequence. It
requires a separately configured epoch and verifies signatures before consuming
receipts. The default unattested path retains UNKNOWN quality. Existing stores
are not automatically migrated when these source/configuration pins change.
