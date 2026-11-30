# Signed simulator observation evidence

The [verifier](../tools/simulator_evidence.py) adds a detached project statement
for simulated required hardware, paired with an actual authenticated SunSpec
readback. This is an explicit optional mode of the durable observation inbox.
The configured peer certificate's private key signs the canonical statement
using SHA-384; the local test authority issues an ECDSA P-384 certificate. The
consumer verifies the detached signature with the certificate public key and
checks its DER SHA-256 against the certificate pin used by the actual TLS poll.
The consumer never invokes the signing function.

The signed statement binds:

- exact received register-block SHA-256 and accepted configuration SHA-256;
- configured peer-certificate pin and simulator boot epoch;
- consecutive simulator sequence and strictly increasing observation time;
- explicit GOOD/BAD/UNKNOWN quality;
- SIMULATED_CLOCK authority with at most 100 ms declared uncertainty;
- GENERIC_SIMULATED_CALIBRATION_V1 calibration label.

The configuration must explicitly enable a simulator epoch. The unqualified
consume() path is refused in that mode; consume_simulated() cannot enable it
through a payload in an ordinary inbox. Changing certificate, epoch or source
pins requires an explicitly accepted new configuration/store, not automatic
reset. Exact consecutive sequences are required; gaps need a future reviewed
reconciliation policy. The signed block can legitimately remain unchanged while
sequence/time advances; repeated physical values alone are not rejected.

## Atomic validation and qualification

The source observation must precede collector acquisition, and acquisition must
precede evaluation. Age plus declared uncertainty must fit the configured
freshness window. Replayed/reset/out-of-order sequence, non-increasing source
time, future/stale observations, unknown clock/calibration labels and excess
uncertainty fail before consumption. Signature or decoder failure commits
neither evidence nor the local consumption watermark. Accepted signed statements
and their public certificate are retained atomically with that watermark.
Stored proof digests and sequence continuity are checked on reopen; this is not
an authenticated storage log or privileged rollback defense. Signature checks
occur when consuming new evidence; historical cryptographic re-audit is not
performed automatically on reopen.

Valid GOOD statements produce simulation-scoped numeric BEDES observations with
SIGNED_SIMULATOR_OBSERVATION time basis and SIMULATED_CLOCK_BOUND confidence.
BAD/UNKNOWN statements remain held and consume their accepted sequence. The
unattested path still assigns UNKNOWN. This extends the explicit test simulation
contract; it does not establish physical calibration, external UTC synchronization
or truthfulness of an authorized signer. An authorized compromised simulator can
sign false data. Independent model/physical-oracle checks remain pending.
BEDES sourceAuthenticated remains false, assetTruthQualified remains false,
control remains DENY and no native Source writes or DI nodes are created.

## Transport and verification scope

The Modbus window and protocol are unchanged. The detached statement is supplied
out of band by the trusted local test driver, not through a standardized Modbus
clock/quality field or a new remote service. No new network route is introduced;
the existing test-only mTLS peer link is reused. Binding the signing certificate
to the acquisition pin does not qualify a real third-party device or define a
production attestation transport. Certificate validation occurs at acquisition;
consumer-side continuous revocation/requalification beyond that poll is pending.

The local 2026-11-30 live probe used actual TLSv1.3 / TLS_AES_256_GCM_SHA384 /
X25519MLKEM768 polls and real detached signatures, yielding 12.5 A, 230 V
line-neutral, 400 V line-line and 60 Hz under signed GOOD simulator evidence.
After reopening the inbox, replayed prior evidence and a tampered signature were
refused. Tests additionally cover semantic mutations even when re-signed by the
test authority, uncertainty-aware expiry, quality holds, disabled-mode bypass,
proof corruption and decoder rollback.

From the Machines repository root, with installed OpenSSL and Python 3.15+:

```bash
python3 -m unittest discover \
  -s machine_factory/domains/energyInfrastructure/tools -p test_simulator_evidence.py
python3 machine_factory/domains/energyInfrastructure/tools/run_simulator_evidence_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack
```

The live probe creates and deletes disposable CA/key/inbox material, changes no
installed trust or running service, and reuses authoritative CI PKI/localAI TLS
helpers. No production evidence or acceptance receipt is generated. This advances
EI09/EI11/EI15 preparation. All 43 integrated cases remain NOT_RUN; domain
admission remains unperformed. Native Source bindings and integrated false-but-
authenticated observation scenarios remain required work.

The [independent steady-state screen](independent-observation-oracle.md) now
holds signed values outside separately pinned fixture ranges. A valid signature
alone cannot override those ranges. In-range false data, other operating
scenarios, DER/SOC plausibility and physical/model-state consistency remain
unqualified; this screen does not complete the independent-oracle requirement.
