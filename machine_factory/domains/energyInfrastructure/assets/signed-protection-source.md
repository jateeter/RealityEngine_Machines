# Signed simulator source for protection measurements

SignedProtectionSource releases samples to the protection adapter only after
freezing the input envelope and checking a pinned P-384 signer certificate, SHA384 signature, exact plant/epoch
binding, profile/calibration revision, measurement schema, freshness and durable
sequence order. It accepts no caller-provided verified flag. Keys belong to the
trusted test producer and are never provisioned to the consumer store.

The owner explicitly creates a private source store outside the repository with
one signer fingerprint, plant binding and epoch. Accepted sequence, observation
time and evaluation-clock high-water marks are committed before returning a copy
of the sample. Reopening preserves replay exclusion. Invalid evidence changes
neither source replay state nor simulated plant state. A valid sample consumed
before a later failure remains consumed; a retry needs a new signed observation.
Missing, changed-scope or source-drifted stores cannot automatically reseed.

The provider verifies each sample independently at the protection adapter's
pre-evaluation and precommit checks. The relay then applies its own quality,
state-snapshot, freshness and protection limits. A signed UNKNOWN remains unknown;
a valid signature cannot grant health, command permission or model authority.
Certificate validity is checked with the pinned leaf treated as the explicit
trust anchor, not by asserting an organizational CA enrollment or device role.

## Actual component evidence

Run from the repository root:

```bash
PYTHONPATH=machine_factory/domains/energyInfrastructure/tools python3 -m unittest \
  test_signed_protection_source test_signed_protected_plant -v
```

Tests use actual P-384 keys/signatures and private SQLite stores. They verify
payload tampering, forged verified flags, wrong signer/scope/profile/epoch,
reordered sequences, stale/future/unknown data, malformed units and replay after
reopen. Actual durable-plant tests verify two healthy signed samples produce the
4.375 kWh held-interval result; an altered payload produces no plant change; and
a signed late frequency fault persists OPEN while rolling candidate state back.

## Boundaries and remaining qualification

This authenticates detached TEST_ONLY simulator assertions. The signer can still
assert false measurements; no independent physical truth, calibration attestation,
production certificate enrollment/revocation, independent metering or process
availability is established. Freshness uses an explicit trusted local simulation
evaluation clock; distributed time authority is not qualified.

The provider is local trusted code. No listener, network conduit, new mTLS profile
or protocol extension is introduced. Existing signed SunSpec/native ingress is a
separate path; joining both source paths to the AC01 native command runner and
qualifying secure actual peer transport remain required. Source replay state is
owner-private, not protected against privileged rollback/replacement. All 43
integrated cases remain NOT_RUN and operating control remains DENY.

Mutation tests change the caller envelope during actual signature verification
and confirm that only the frozen signed sample can be released. Source/profile
drift during crypto I/O refuses consumption before replay state is committed.
