# Native command and secure protection peer rehearsal

The combined TEST_ONLY probe joins signed SunSpec acquisition and the fresh C++
validity gate with signed protection samples delivered by an actual loopback mTLS
peer. The receiver checks CA/CRL, hostname, bilateral leaf pins and the selected
TLS 1.3 cipher/group profile. The pinned TLS server certificate is also the pinned
signer certificate used by SignedProtectionSource. No caller authentication flags
or unsigned measurement fallback are accepted.

The read-only project test protocol accepts PROTECT1 followed by newline and
returns one bounded 16 KiB length-prefixed JSON evidence envelope. It is not an
OPC UA, OASIS or Modbus protocol implementation. It has no actuator operation,
public listener, discovery or reconnect/replay loop. Every connection is bounded
and disposable; signing keys and source/plant databases remain outside source.

Run from the repository root:

```bash
python3 machine_factory/domains/energyInfrastructure/tools/run_native_protection_peer.py \
  --test-only --cpp-root ../RealityEngine_CPP --ci-root ../RealityEngine_CI \
  --localai-root ../localAIStack
```

Each scenario creates a distinct isolated generic plant, source epoch and durable
intent; a fresh native observation is acquired immediately before its one-use
command. Healthy signed reads at both protection boundaries must allow exactly
one discharge to 4.375 kWh and durable acknowledgement. A signed late frequency
fault must persist OPEN with unchanged plant state. Payload tampering and replay
must leave intent PENDING and plant state unchanged. Boundary assertions require
negative scenarios to reach the sensor adapter, so unrelated native refusal is
not mistaken for a successful signature/replay test.

The probe also measures both ends of actual TLS connections and refuses wrong
server pin, unauthorized client, absent certificate, TLS 1.2, a nonprofile cipher,
plaintext and a client revoked in a newly loaded CRL. Startup CRL enforcement is
not automatic live-session revocation. The original one-second native lease is
unchanged; a slow combined path must refuse rather than extend that lease.

This joins actual software components, not all of AC01. Voltage/frequency and
opening state are explicit signed generic simulator assertions. The plant has
held intervals and a logical interlock, not electrical breaker dynamics or
independent physical measurements. Only one current C++ core is exercised here;
deployed quorum, follower qualification, reviewed limits, lifecycle/fallback
response and full admission remain separate. All 43 integrated cases stay NOT_RUN
and operating control remains DENY.
