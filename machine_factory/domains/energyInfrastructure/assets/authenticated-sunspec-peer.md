# Authenticated simulated SunSpec peer

The [peer implementation](../tools/sunspec_tls_peer.py) now exchanges actual
Modbus MBAP bytes over TLS with an isolated simulated SunSpec 203 server.
The [explicit probe](../tools/run_sunspec_peer_probe.py) creates its own temporary
CA and certificates using RealityEngine_CI scripts/lib/re_pki.py. It uses
localAIStack services/api/core/lane_tls.py for the authoritative TLS contexts,
including TLS 1.3, approved AEAD suites, preferred hybrid key exchange and CRL
checks. Both peers verify the CA and pin the expected leaf certificate; the
client also checks the server hostname. No installed trust store or running
service is changed. Temporary keys are deleted at probe completion.

The selected read-only project profile uses unit 1, zero-based register address
0 and exactly 107 registers containing the complete selected model 203 block.
Function 03 is the only supported function. No model-chain discovery, common
model, arbitrary register window, command/write path or production deployment is
provided. Each bounded connection serves one transaction, with 3-second socket
timeouts, MBAP size/header checks and transaction/unit/response correlation.
There is no automatic retry. Repeated reads are allowed; this is not an
application-level anti-replay/sequence policy for telemetry or commands.

The [Modbus Organization specification overview](https://www.modbus.org/modbus-specifications)
describes Modbus Security's TLS and mutual X.509 authentication. It also specifies
port 802 and certificate-role authorization. This fixture uses an ephemeral
loopback port and bilateral certificate pin authorization; no full Modbus
Security conformance, certificate RoleOID support or third-party peer
interoperability is claimed. The transport link is recorded separately in
RealityEngine_CI config/transport-inventory.json as TEST_ONLY native software.

## Observed isolated probe

The 2026-11-30 local run negotiated TLSv1.3, TLS_AES_256_GCM_SHA384 and
X25519MLKEM768. Received register bytes passed through the actual BEDES electrical
adapter and yielded 12.5 A total current, 230 V average line-neutral voltage,
400 V average line-line voltage and 60 Hz. The readback SHA-256 was
35de99025e857e3341cb0d3f7b4631a7c6c90df448d8c1e9081cb31d60d945ac.

Live negative probes refused wrong server pin, unapproved same-CA client,
missing client certificate, revoked client certificate, TLS 1.2, AES-128,
plaintext and function-06 writes. Writes returned Illegal Function and the
read-only image remained unchanged. Pure protocol tests independently check
wire vectors, malformed/truncated frames, wrong transaction/unit/model responses,
unsupported windows, fragmentation and transport/pin rejection.

Peer-certificate authentication is reported separately from asset-truth
qualification. The data and observation clock remain synthetic; the BEDES
adapter's sourceAuthenticated flag remains false rather than being upgraded
solely because a test endpoint was authenticated. No authenticated asset binding,
clock confidence, sequence/topology revision, calibration uncertainty or physical
accuracy is proven. No native Source writes or runtime DI nodes are created.

## Reproduction

Use Python 3.15+ with the TLS suite/group APIs and installed sibling dependencies:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_sunspec_peer_probe.py \
  --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack
```

The probe binds only 127.0.0.1 at an OS-assigned port. A missing prerequisite or
unexpected acceptance fails the run. It neither installs dependencies nor
changes global configuration. Hosted checks exercise pure protocol contracts;
the live probe is a separate local verification. Real provider/device identity,
certificate lifecycle beyond the tested revocation path, full protocol options,
native Source regions and integrated fault/lifecycle cases remain pending.
This advances EI05/EI09/EI15/EI18 preparation. All 43 integrated acceptance cases
remain NOT_RUN; control remains DENY and domain admission is unperformed.
