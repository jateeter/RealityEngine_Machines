# Quarantined backup recovery

The explicit TEST_ONLY [backup recovery helper](../tools/backup_recovery.py)
preserves a pinned backup as an evidence archive. It creates fresh active stores;
it never installs archived receipts, signed proofs, enrollments or revocations as
active SQLite state. An old database image can contain grants that predate a
revocation, so recovering that image directly would permit rollback of policy.

The owner first quiesces both original stores and calls `export_test_only`.
The private read-only archive contains opaque database images, their digests,
original identities and configuration. Export refuses rollback-journal/WAL
sidecars. This is a quiescent export helper, not an atomic live two-store backup
service; callers must stop writers before export. No archived SQL is executed.

The owner retains the returned SHA-256 pin independently of the archive. The
recovery call requires that explicit pin; it does not learn trust from the same
backup. Reading requires a bounded private regular owner file, mode 0400, one
hard link and no final symlink. The pin covers exact archive bytes, including
whitespace, and each embedded image digest is checked before creating state.
This checks archive provenance/integrity, not the truth of its observations.

Recovery requires a fresh meter certificate, simulator epoch and current pinned
projection configuration. The destination must be new and private. The helper
writes the unchanged archive into quarantine, creates an empty inbox with a new
ID, and creates an empty writer authority with a new ID. It permanently blocks
the archived meter certificate in that new authority. It provisions a fresh
local bootstrap and returns its new pin to the caller; no enrollment is granted.
The owner must explicitly approve that pin and enroll the fresh scope through
the existing local bootstrap workflow before scoped ingress is available. Fresh
acquisition and signed simulation evidence are required for consumption.

The owner must stop and retire the original lane before switching to the new
one. The helper does not stop existing runtimes, revoke network certificates,
change an operating installation, import old approvals or delete old records.
A partial failure leaves its destination for inspection; recovery never merges
with or overwrites an existing destination. Keep raw backups and pins outside
source and handle them as private operational records.

The isolated probe is reproducible with disposable CI-issued PKI and actual
mTLS software peers:

```bash
python3 tools/run_backup_recovery_probe.py --test-only \
  --ci-root /path/to/RealityEngine_CI --localai-root /path/to/localAIStack
```

It backs up an enrolled signed-simulation lane before revoking the original
grant, then checks that the archive cannot carry that grant into the fresh
lane. It refuses wrong pins, reused epochs/certificates, old authority/bootstrap
identities, old configuration, old receipts/evidence, implicit enrollment and
existing recovery destinations. A fresh explicit enrollment and signed
acquisition can qualify simulation data only; no native write or control action
occurs. Separate input tests check exact-byte pins and unsafe archive files.

This is supported-path quarantine and requalification, not protection against
an administrator restoring an entire old installation and its trusted pins,
rolling back the independent trust anchor, or bypassing this helper. Production
anti-rollback needs an independently durable authority/checkpoint and deployment
integration. Power/disk failure, native delivery, deployment rollback and
integrated AC43 remain unqualified. All 43 integrated cases remain NOT_RUN.
