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


## Measured runtime composition — 2 December 2026

[The runtime provenance record](../acceptance/ei05-runtime-provenance.json) binds a fresh successful 16-vector meter option execution and eight security/projection rejection checks to source `49d6f171635455604a1ed8e09bc546f77b1fe4a7`. The collector hashes the interpreter, Python TLS extension, OpenSSL executable, Node executable and discovered non-system native libraries, plus an overinclusive 209-file local tool/external-source inventory. The loaded standard-library inventory contains 119 files. Hashed pre-execution inputs were unchanged afterward; no unclassified loaded Python file was observed. This is a bounded provenance observation, not a trusted build signature or proof of absence of all dependency substitution.

Python 3.15.2 uses OpenSSL 4.1.0; Node 26.13.1 reports bundled OpenSSL 3.5.9. These are distinct TLS implementations in the measured meter/projection path. Supplier SPDX 2.3 receipts cover the installed Python and CLI/linked OpenSSL packages. Node's binary, reported bundled versions and license are recorded, but its nvm installation has no corresponding supplier installation/SBOM receipt. That blocks complete dependency qualification. The collector neither installs a replacement runtime nor treats a version string as provenance.

Source license receipts identify Machines/CI MIT, localAI Apache-2.0, the retained SunSpec model license and runtime supplier license files. These are hashed observations of license texts, not an independent legal approval. Supplier package composition is not independently proven complete. OS shared-cache libraries are identified as external dependencies but not hashed; statically bundled libraries require supplier composition review. No vulnerability query or clearance was performed, and the database vintage is explicitly null.

Immediate follow-through: acquire and verify the existing Node distribution's official composition/license provenance, review bundled dependencies and the OS boundary, perform a dated vulnerability review, and obtain independent license/profile disposition. EI05 stays open and full AC06 remains pending. The executed paths add zero complete acceptance cases.


## Node distribution and bundled license evidence — 2 December 2026

[Archive verification](../acceptance/ei05-node-distribution.json) narrows the earlier missing-provenance finding. The existing nvm cached macOS arm64 archive matches SHA256 `af6202f5370a3a5209e85dc543758dfd9f44c8726626a236730cd603a67a8559` from the [official Node release checksum endpoint](https://nodejs.org/dist/v26.13.1/SHASUMS256.txt). Installed `bin/node` and the aggregate `LICENSE` are byte-identical to their selected regular-file archive members. No archive files were extracted or installed. The [official release page](https://nodejs.org/en/blog/release/v26.13.1) identifies this distribution.

The reproducible verifier inventories 43 bundled license sections with line ranges and section hashes, plus runtime-reported component versions. The license bundle includes build/test/distribution components as well as runtime dependencies; those sections must not be equated with 43 dynamically loaded libraries. License expressions remain unasserted pending review. This is derived composition evidence, not an upstream supplier SBOM or independent legal approval.

The checksum and detached signature receipts are retained in `intake/node-runtime/`. At the time of that historical distribution receipt, signature verification was not complete and no verifier installation or global key import had been attempted. The supplementary OpenPGP execution below records the later authorized isolated installation and successful cryptographic check. HTTPS checksum agreement and installed/archive equality establish a bounded content match, not release-signing authenticity. Complete supplier composition, static/bundled dependency review, OS boundary, dated vulnerability review and independent approval remain open. Historical runtime reports retain their original observations; this newer receipt supplements them.

Reproduce with `tools/verify_ei05_node_distribution.py --archive <existing-cache>/node-v26.13.1-darwin-arm64.tar.xz --checksums intake/node-runtime/SHASUMS256-v26.13.1.txt --signature intake/node-runtime/SHASUMS256-v26.13.1.txt.sig --node <installed>/bin/node --release v26.13.1`, resolving paths from the domain directory. Three focused tests verify exact/unique checksum selection, license pointers and rejection of installed-file/archive substitution before executing Node. This provenance-only change adds no complete acceptance cases and does not require rerunning unchanged control behavior.


## Dated advisory gate — 2 December 2026

[Review scope and source receipts](ei05-advisory-review.json) and the [executable gate result](../acceptance/ei05-advisory-result.json) now replace the earlier NOT_PERFORMED status for this bounded subset only. The gate finds five component/advisory affected-version matches across Python OpenSSL 4.1.0 and Node OpenSSL 3.5.9. [OpenSSL's December 1 advisory](https://openssl-library.org/news/secadv/20261201.txt) supplies the version ranges. Exposure and independent disposition remain open; passing mTLS tests does not clear these findings. No runtime upgrade was performed.

The current [Node announcement](https://nodejs.org/en/blog/vulnerability/december-2026-security-releases), updated December 2, announces a December 9 security release affecting the 26.x line, with a maximum announced severity of HIGH. Details remain undisclosed. The gate therefore remains blocked even if a reviewed OpenSSL version range no longer matches; it never invents a CVE or fixed Node version.

Run `python3 tools/check_ei05_advisories.py` from the domain directory. Exit 2 deliberately means unresolved findings. The input runtime-evidence SHA must match; altered runtime versions require a new review. Exact stable version parsing rejects unknown vendor/prerelease suffixes rather than silently clearing them. Two focused tests cover fixed-version boundaries and pending disclosures. This is not a complete historical database, all-dependency review, risk acceptance or security clearance. The historical runtime review preceded the later isolated OpenPGP check below. Cryptographic verification is now recorded separately; signer approval and independent runtime qualification still remain pending.


## macOS platform signature context

[The signature observation](../acceptance/ei05-platform-signature.json) preserves an initial restricted-context failure and a successful unsandboxed strict codesign verification of the same Node SHA256. The latter reports valid-on-disk and designated-requirement satisfaction, with displayed Node.js Foundation identity. This narrows the local artifact check; it is not an independently pinned signer approval, notarization/online revocation result or OpenPGP verification of SHASUMS. Runtime advisories remain open.


## Factor-provider conduit verification

[Actual HTTPS provider evidence](../acceptance/factor-provider-transport.json) records a successful pinned-mTLS read, nine refused negatives (server pin/name, client authorization/certificate, CA, TLS 1.2, nonprofile suite, plaintext and revocation), followed by a successful read with a newly approved isolated identity. The final positive read prevents a blanket provider outage from satisfying all negative checks. Server contexts must enforce the required TLS/certificate settings before listening. Source pins and raw stderr hashes are retained; expected refusal tracebacks are not erased. This test conduit adds no complete AC40 pass, live-session rotation, vulnerability clearance or production identity approval.


## Authorized isolated OpenPGP verification

After explicit owner authorization, OpenPGP.js 6.3.3 and eckey-utils 0.7.14 were installed only in a private task-owned temporary directory, with lifecycle scripts disabled and separate empty task-owned npm configuration files. No global configuration, trust store or keyring was changed. Exact distribution integrities match the previously reviewed package metadata; all 47 installed files match their verified archive members. Package versions, licenses, content hashes and limitations are retained in `acceptance/ei05-openpgp-verifier-installation.json`. These verifier packages are not added as domain/runtime dependencies or redistributed here.

`acceptance/ei05-node-release-signature.json` records actual verification of the retained binary detached signature against the exact SHASUMS bytes. The signer fingerprint is `5BE8A3F6C8A5C01D106C0AD820B1A390B168D356`, published by the [Node.js release-key project](https://github.com/nodejs/release-keys/blob/481637f813e912c4aa3622d7964ab426c97b8e8d/README.md). The key source is pinned to that commit, and the verifier checks the fingerprint before use. It awaits the signature verification result and verifies the cached ARM64 archive against the exact unique signed checksum entry. Both mutated checksum bytes and mutated signature bytes are refused. Installed verifier bytes are pinned and checked before and after execution.

The verified archive SHA256 remains `af6202f5370a3a5209e85dc543758dfd9f44c8726626a236730cd603a67a8559`. Together with the earlier installed-file/archive comparisons, this supplements the artifact provenance chain. Historical receipts remain unchanged. This is self-hosted verification using the existing Node runtime, not independent runtime qualification, owner signer-allowlist approval, full supplier SBOM, vulnerability clearance or admission. Existing runtime advisories remain blocked.

Reproduce with `node tools/verify_node_release_signature.mjs <approved-isolated-verifier-directory> <pinned-public-key.asc> intake/node-runtime/SHASUMS256-v26.13.1.txt intake/node-runtime/SHASUMS256-v26.13.1.txt.sig <existing-node-archive>`. The verifier rejects package tree/version drift before importing third-party code. It performs no installation or network request itself. Its OpenPGP API behavior follows the [official verifier documentation](https://docs.openpgpjs.org/).

An initial npm configuration attempt and a verifier metadata-Promise handling error were corrected in separate executions, with their original logs retained. A separate TLS 1.3 archive fetch failed with a protocol-version alert; it was not downgraded. The already installed content-addressed npm cache supplied the archive bytes, verified against the reviewed SHA512 values before verifier execution. The installation transport profile itself is not qualified by this evidence.
