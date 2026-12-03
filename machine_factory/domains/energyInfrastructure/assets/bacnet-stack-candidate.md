# BACnet stack candidate for energy asset integration

The owner supplied [bacnet-stack/bacnet-stack](https://github.com/bacnet-stack/bacnet-stack).
This assessment pins inspected source to commit
[23d0fbf9756932569c8ac9611d36101642f31c1a](https://github.com/bacnet-stack/bacnet-stack/commit/23d0fbf9756932569c8ac9611d36101642f31c1a).
It is a candidate protocol implementation, not an adopted dependency, qualified
binary, normative standards text or BTL certification of our domain. No upstream
code has been installed, built or vendored in this step.

## Fit and authority boundaries

The [upstream overview](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/README.md)
describes a portable C library, object/property services, multiple BACnet data
links and command-line client/server examples. This offers a concrete candidate
for building/device point acquisition and simulated asset peers. Its
[SC hub example](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/apps/sc-hub/README.md)
provides a starting topology for isolated hub, server and client experiments.

FSGIM remains the energy asset/function umbrella, OPC UA DI remains the selected
identity/device integration context, and BEDES/BuildingSync supplies the selected
attribute/metric exchange context. BACnet object/property identities need explicit
crosswalks to those existing contracts, including unit/sign, status, reliability,
out-of-service, timestamp and revision semantics. A BACnet transport or object
library does not supply the OASIS EI/CTS transaction model, carbon methodology or
independent electrical protection. It cannot replace those domain contracts.

## Secure profile and implementation gaps

The [BACnet/SC implementation notes](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/src/bacnet/datalink/bsc/README.md)
identify optional SC support, WebSocket dependencies and constraints. Inspect and
pin libwebsockets build flags: those notes require LWS_MAX_SMP greater than one
and describe possible packet loss when peer size limits differ. They also list
certificate-management properties that are unsupported or read-only. These are
qualification tasks, not capabilities inferred from the presence of SC code.

The [BSD client implementation](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/ports/bsd/websocket-cli.c)
defaults its self-signed/hostname-bypass toggle off. That bypass must remain off.
The [BSD server implementation](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/ports/bsd/websocket-srv.c)
requires client certificates and loads issuer trust. Our actual TLS version,
cipher/group, peer authorization, identity-to-device binding and revocation
behavior still require measured tests; code/configuration alone is insufficient.

Upstream's [security policy](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/SECURITY.md)
records historical SC client-trust, hub authentication/identity-binding and parser
advisories with patched versions. Pin a reviewed revision and applicable fixes;
reproduce the relevant negative identity/parser tests before any adoption. This
inspection does not certify absence of vulnerabilities.

The [macOS SC workflow](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/.github/workflows/bsc-tests-macos.yml)
builds BSD-port tests but leaves node and datalink executions disabled with
comments indicating they do not complete. Require our own bounded completion,
shutdown and failure tests. A source build or upstream badge cannot substitute.
The [build definition](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/CMakeLists.txt)
exposes BACDL_BSC and libwebsockets/OpenSSL dependencies; compatible installed
versions and build flags have not been verified on this host.

## Scoped integration roadmap

1. **EI04/EI05:** pin a reviewed source revision and per-file/dependency SBOM;
   freeze a minimal BACnet/SC profile and simulated Device/point identities. Map
   only selected point properties to FSGIM/DI/BEDES with explicit unsupported
   services and quality/unit/time exclusions. Obtain the applicable normative
   edition separately before claiming conformance.
2. **EI09/EI18:** build in an isolated task directory using existing approved
   tooling. Start read-only simulated peers and map actual ReadProperty responses
   and status changes into the observation contract. Test identity collisions,
   malformed values, stale status, disconnect and payload limits. No discovered
   device becomes trusted merely by responding.
3. **EI15:** enforce and measure the selected secure profile, certificate roles,
   CA/hostname validation, authorized device/VMAC bindings, credential lifecycle
   and rogue hub/client refusal. Add actual measured links to the transport
   inventory/BOM; never relabel plaintext BACnet/IP as secure.
4. **EI10/EI11:** keep all writes disabled until RF01–RF08 in the
   [command decision](command-transaction-decision.md) are mapped to actual
   receiver semantics. Priority arrays, overrides and relinquishment cannot
   bypass current-state, scope, generation or expiry checks. Receiver-side
   deduplication/readback and unknown completion require explicit implementation.
5. **EI16/EI17/EI24:** qualify selected peers against AC06/AC07/AC09/AC10/AC12–AC16,
   AC19/AC20/AC40/AC43 as applicable, then connect the native candidate and
   independent protection. Retain tested source hashes, real peer traces and
   simulation fidelity limits. Do not mark cases passed from a library build.

The current custom protection peer remains an isolated test transport; it is not
BACnet/SC and is not silently replaced by this candidate. All 43 integrated cases
remain NOT_RUN. Software licensing/rights and new installation requirements must
be resolved before vendoring or changing the host installation.

## Rights and reproducibility

The [upstream licensing overview](https://github.com/bacnet-stack/bacnet-stack/blob/23d0fbf9756932569c8ac9611d36101642f31c1a/license/readme.txt)
and README identify GPL-2.0-or-later WITH GCC-exception-2.0 for covered library
files and separate permissive identifiers for some examples/templates. Retain
per-file SPDX notices and review transitive dependencies; a repository-wide
license label is insufficient. This record contains analysis and source links,
not copied library code, an approved RAG index or a redistribution decision.
