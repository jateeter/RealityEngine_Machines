# EI05 interoperability profile and peer selection

## Implemented meter subset

[The frozen project profile](ei05-meter-peer-profile.json) binds the actual Python server/client, SunSpec model 203 source, point profiles and executable option oracle by SHA256. It supplies wire encoding, addressing, models, units/sign boundaries, security, timeout, unsupported service semantics and simulated hardware scope. Immutable source commits supplement hashes in execution reports. Profile changes require review and a new execution; a changed source hash blocks the probe.

This peer intentionally starts the model header at address zero. It does not discover or emulate an entire SunSpec device address space. Model 103 remains an offline decoder. Fixture time/quality/identity are not natively acquired measurements. Read-only acquisition carries no event priority, supersession or cancellation authority. Unsupported writes return an exception and never reach an actuator.

The matrix executes one successful read, five unsupported functions, five unsupported windows, a malformed read and four invalid headers over actual pinned mTLS. Literal request bytes and expected response PDUs avoid using the server frame builder as the oracle. A final read verifies the immutable simulated image. These are narrower checks than complete AC06, which still needs every selected interface and simulated role.

## Interface dispositions

| Interface | Actual selected scope | Remaining qualification |
|---|---|---|
| SunSpec model 203 | Python project read-only peer; source-pinned profile above | Independent profile/license review, full runtime/dependency SBOM, native quality/time, dynamic device model |
| SunSpec model 103 | Offline point decoding only | Wire peer and complete option matrix not selected |
| IEEE 2030.5 / utility CSIP | Documentary example only | Exact edition/options, lawful normative source, native XML/REST peer pair, identity compatibility and lifecycle tests; CUPID JSON is not a substitute |
| OASIS Energy Interoperation / CTS | Existing source-bound project participant and CTS profile | Complete native schema/wire pair and option/priority/cancel/error coverage; no blanket conformance claim |
| OPC UA Device Integration | Pinned DI 1.05.0/core 1.05.04 source type facets | Runtime SDK and peer pair, security policy, namespace roundtrip and method tests |
| BACnet | Separate V0.0.4 candidate roadmap in local fork | Adoption decision, BACnet/SC peer/build and security remediation; no runtime selected here |
| DNP3 / IEC 61850 / IEC 60870 | Inventory candidates, not active project peers | Reference-scenario need, licensing/maintenance review, version/options, peer and simulator selection |
| Signed protection / native command gateway | Existing project synthetic peers and protection profile | Complete reviewed grid dynamics, time/calibration and commissioning matrix; not native utility protocol certification |
| Carbon factor HTTPS | Actual isolated synthetic provider in accounting harness | Revision authorization defect #401, production-provider rights/semantics and full outage-control qualification |

FSGIM remains the integration umbrella where applicable; OPC UA DI type facets supplement asset identity. These projections do not assert normative class/property equivalence. All required hardware is simulated, and generic/template assets are permitted. External source model licensing is retained in intake; it is not an approved dependency SBOM. The profile records that distinction instead of inventing license approval or named reviewers.

## Reproduction and acceptance boundary

From the repository root, run `python3 machine_factory/domains/energyInfrastructure/tools/run_ei05_meter_options.py --test-only --ci-root ../RealityEngine_CI --localai-root ../localAIStack` with isolated loopback networking and the existing qualified TLS runtime. Run `run_sunspec_peer_probe.py` with the same arguments for identity, downgrade, revocation and projection checks. Neither installs software nor starts persistent services. Private PKI uses task-owned temporary directories. Record outputs outside source.

EI05 remains open until every required interface has a reviewed selection or explicit scenario exclusion, version/license/SBOM evidence, model mappings and reproducible oracles. EI18 owns complete simulated hardware coverage. Independent review and actual domain admission remain mandatory. No physical equipment certificate or all-conduit security approval is claimed.

## Executed evidence — 2 December 2026

At source `4fc4a00d3ccd7948a75c79e25099516a013cb380`, all 16 option vectors passed over actual pinned mTLS, followed by an unchanged-image read. The existing security/projection probe passed eight rejection checks: wrong server pin, unapproved client, missing client certificate, TLS 1.2, nonprofile cipher, plaintext, write and revoked client. [Execution summary](../acceptance/ei05-meter-execution.json) pins the profile, external sources and raw reports. Nine focused framing/client tests and package integrity also passed. These tests add zero complete acceptance cases. Actual negotiated meter transport was TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768. Live session certificate rotation, independent vendor peers, full dependency SBOM and independent reviewer disposition remain unverified.
