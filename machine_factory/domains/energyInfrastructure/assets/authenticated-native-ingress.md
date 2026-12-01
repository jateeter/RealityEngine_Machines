# Authenticated ingress into the native simulation gate

The [ingress owner](../tools/authenticated_observation_ingress.py) connects the
existing durable signed-simulator inbox to the [native validity gate](observation-validity-gate.md)
through a freshly built [in-process C ABI](../tools/native_observation_core.cpp).
This is an isolated TEST_ONLY software path, not an accepted PE service, operating
command gateway or physical-source qualification.

## Data and authority flow

1. The existing read-only SunSpec client polls an ephemeral simulated peer using
   the project TLS profile, mutual certificates and bilateral certificate pins.
   Only the authenticated poll inserts bytes into the private inbox.
2. A short-lived process-local grant now requires explicit [durable writer enrollment](writer-authority.md) and binds the inbox identity, complete inbox
   configuration digest, TLS/signing certificate pin, simulator epoch, candidate,
   gate/bridge source pins and local lease duration. Only trusted owner code issues
   this TEST_ONLY capability; payloads cannot claim a grant or authenticated state.
3. Delivery names a stored sequence. The inbox verifies the detached signature,
   configuration/epoch, block digest, time/quality evidence and durable consecutive
   sequence before projecting BEDES values and applying the independent oracle.
   Caller evidence is copied before verification; callers cannot supply the frame.
4. The owner checks grant scope/source drift and remaining sample freshness, then
   calls the native library in the same process. The native boundary adds no new
   process hop; the existing Node projection child remains a separately unqualified
   transport boundary (see authority-bootstrap.md).
5. The native owner registers one private 32-cell sensor and serializes access to
   its actual RE/PE cores. Gate-owned ingress mints the monotonic lease. Candidate
   and merged classification must be eligible before a counter-only local simulation
   callback. Sample freshness and grant expiry/revocation are checked again at use.

The Python owner serializes delivery and native lifetime calls; the C ABI also
locks its core. A weak owner callback checks process-local grant validity without
accepting network assertions. Close destroys the native handle; restart constructs
an empty lease. An authentication/projection/native failure revokes the ingress,
all sessions sharing that grant object and its native gate. A deliberately issued
new owner grant is required to resume; grants are not deserialized from a receipt.

Durable inbox consumption commits before native delivery. A crash/failure in that
gap can lose a simulation step; it cannot automatically replay the consumed
receipt. This is at-most-once local consumption, not exactly-once execution or a
distributed transaction. SQLite is not protection against privileged owner rollback.
Grant state is now fenced by the durable writer authority; committed enrollment and certificate-pin revocations survive ordinary reopen. Process-local flags alone are insufficient.

## Scope and remaining integration

The existing `energy-test-only-sunspec-peer` transport link is reused unchanged.
The native boundary is an in-process function call, not a new network service.
No shared engines, existing services, binaries or active regression worktrees are
modified. Native cores and test PKI/materials are owned by private temporary
contexts. The build helper records CPP/source/library provenance and checks for
source changes. SDK, compiler and linked dependencies are not a hermetic release lock.

The signed authority remains a simulated sensor: GOOD signatures do not establish
physical truth. False but correctly signed out-of-range data is held by the
existing narrow fixture oracle. Generic calibration/clock labels and test lease
parameters are not electrical operating limits or physical certification.

The trusted owner is Python code in this process. This does not sandbox arbitrary
code with access to its native handle, protect against a compromised host, provide
production writer enrollment, watch every filesystem/configuration change, or
expose a secure deployed PE API. Production administrative grants, protected bootstrap/rollback defenses, incident
recovery, distributed service contracts, complete build/supply-chain qualification,
cross-engine agreement and actual command authorization remain pending. No physical
actuator or payment adapter is invoked. All 43 integrated cases remain NOT_RUN.

## Reproduction

From the repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_authenticated_native_ingress.py \
  --test-only --cpp-root ../RealityEngine_CPP --ci-root ../RealityEngine_CI \
  --localai-root ../localAIStack
```

The explicit probe freshly builds/loads the native library, then checks genuine
mTLS acquisition, signature verification, native GOOD/HOLD/GOOD dispositions,
independent lease expiry, replay and replay after inbox/native-core reopening.
A named injected owner-clock fixture also expires the Python grant while the
native lease is still live, proving that the owner check runs at native use.
Raw runtime output stays outside source. Unit tests separately use a named native
spy with real signature verification to check that denied ingress never calls the
native writer; they do not stand in for the explicit native probe.

## Initial local result before durable authority

The fresh local run on clean CPP commit
`5c96591930f7f1c42f2ab96689b44ef7cea8f347` passed. The existing peer negotiated
TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768 with mutual certificates and
bilateral pins. Native dispositions were eligible / held / eligible, with exactly
two counter-only callbacks. Independent lease expiry, injected owner expiry at
native use, replay and replay after reopening the inbox/native core were refused;
the restarted core invoked zero callbacks. The package suite passed 280 Python
tests, including 12 ingress boundary tests, and 1,604 corpus artifacts remained
schema-valid. These are scoped local results, not integrated case PASS or admission.
