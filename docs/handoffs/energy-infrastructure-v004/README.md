# Energy-infrastructure V0.0.4 implementation

Owner direction resumes EI04–EI24 and the MQTT follow-up. The [closed V0.0.3 bookkeeping](https://github.com/jateeter/RealityEngine_CI/pull/1088) remains unchanged. This additive implementation area preserves the sealed factory and accepted nominal evidence. The package/domain version is not silently renumbered by the suite milestone.

## First implemented slice — EI04 and MQTT observation mapping

`python3 scripts/energy_v004/coverage.py` audits all 50 actual standards inventory entries rather than inheriting historical 46/47 counts. It checks that all 16 declared BACnet nominal templates have exact unit/property matches to all 49 Source points and flags missing/orphan standards coverage rows. It explicitly leaves normative class qualification and EI04 closure OPEN. [Pinned inputs](inputs/provenance.json) identify exact provider Git objects; no retained worktree is required to reproduce the audit.

`TelemetryProjector` in `scripts/energy_v004/mqtt_telemetry.py` implements a pure observation-only projection of the existing BACnet `source_control.collect()` snapshot into MQTT topic/payload records. It preserves asset/property/Source identity, device/object identity, unit, scale/bias/offset, owner/session/collector epoch, synthetic quality, collector receipt time, sequence, original expiry and manifest digest. Its input is **collector receipt time**, not a fabricated device event time. The caller must obtain the snapshot from the matching independently authenticated collector/owner/session binding; this module is not identity authentication.

Whole-batch validation precedes in-memory replay-state advancement. Missing/extra Sources, changed normalization, unsafe topic segments, expired/future/retained observations, quality/epoch changes, sequence replay and receipt-time rollback refuse. Rejected observations never become healthy zero values. QoS 1 is a requested delivery setting, not proof of broker delivery. `TelemetryReceiver` now validates actual wire payloads against the same explicit binding, preserving original expiry and refusing replay, retained data, mapping/units/identity changes and normalization mismatches before advancing its per-Source in-memory cursor. It does not write Sources. This module has no broker client, socket, PE writes, command subscription, actuation or authority-granting path. Publication failure compensation, durable replay protection across restart and actual Source cleanup remain CI integration work; do not persist/resume its in-memory cursor as an operational recovery mechanism.

Run `python3 scripts/energy_v004/test_v004.py` for independent numeric expectations and adverse-case tests. These are offline component tests, not MQTT TLS/wire or domain acceptance. That initial offline slice installed no broker or package and touched no shared provider. The subsequent explicitly approved isolated live component run is recorded below.

## MQTT architecture evaluation

| Option | Advantages | Qualification work |
| --- | --- | --- |
| Direct MQTT asset simulator | Independent fault/transport scenarios | Duplicates asset physics and invites drift from BACnet oracles |
| Observation-only BACnet wrapper | Reuses 16 coupled asset models and 49 Source mappings | Must preserve clocks, quality, original ownership and independent control/readback; requires TLS/ACL/lifecycle tests |
| Hybrid | Wrapper for plant telemetry; separate synthetic transport/radio faults | Explicitly separate fault generation from plant authority; avoid competing Source writers |

The implemented projection evaluates the wrapper component without selecting the final deployed architecture. Hybrid is the proposed integration direction, subject to CI #1066 review and actual evidence. No BACnet remote property-write path is introduced. Independently authorized MCP/A2A actuation and independent BACnet readback remain the operational path. The later owner-selected ChirpStack LoRaWAN profile is recorded below; no radio qualification is implied.

Isolated fixture broker: **Eclipse Mosquitto**. The owner subsequently approved the pinned pull and task-owned containers; the service is not yet production-qualified. The [project](https://mosquitto.org/) documents EPL/EDL licensing and MQTT 5.0/3.1.1 support. Its [authentication documentation](https://mosquitto.org/documentation/authentication-methods/) requires explicit authentication choice and separately discusses topic access control. [Dynamic security](https://mosquitto.org/documentation/dynamic-security/) supports client/group/role management. These features need configuration and tests; they are not proof of our service security. EMQX is not treated as an interchangeable open-source default: its [vendor licensing statement](https://www.emqx.com/en/news/emqx-adopts-business-source-license) records BSL adoption from 5.9. The pinned image and scoped approval now support only the isolated fixture. Production selection still needs license notices, completed vulnerability assessment, transport-profile qualification, peer trust, per-session ACLs and a reviewed deployment plan. No global trust-store approval is granted.

## Execution queue for all remaining EI workstreams

| Workstream | Next exit evidence |
| --- | --- |
| EI04 #268 | Per-standard applicability/taxonomy dispositions and actual class→template→simulator receipts; retain explicit uncovered requirements; BACnet surrogate does not imply normative equivalence |
| EI05 #269 | Selected peer/profile option matrix and field-level semantic mappings, including MQTT transport profile |
| EI06 #270 | Reviewed simulation envelopes, operating transitions and independent protection assertions |
| EI07 #271 | Named risk decisions, deterministic dynamic threat and deny/hold behavior under adverse observations |
| EI08 #272 | Implement 187 identity dispositions into the actual candidate with topology/bus/composition tests |
| EI09 #273 | Authenticated adapters/Source normalization; integrate wrapper mapping with actual TLS broker and PE input |
| EI10 #274 | Independently authorized typed dispatch and feasibility gates for all supported assets |
| EI11 #275 | Durable ACK/readback/retirement and explicit interrupted-state reconciliation without replay/regrant |
| EI12 #276 | Complete live specialist operating roles, trusted bindings, independent authorization and capability evidence |
| EI13 #277 | Rights-approved RAG collection/indexing/retrieval, isolation, injection/leakage and retirement evaluation |
| EI14 #278 | Reviewed factors, temporal/geographic/boundary policy, energy/carbon oracles and revision/uncertainty tests |
| EI15 #279 | Complete transport identity/rotation/revocation, pinned builds and supply-chain evidence |
| EI16 #280 | Reconcile and genuinely run all 43 cases on the final reviewed scope; scoped AC01 proof is not blanket acceptance |
| EI17 #281 | Complete adversarial OT/agent/model refusal and residual-risk evidence |
| EI18 #282 | Versioned simulated counterpart for every required hardware role; generic templates allowed |
| EI19 #283 | Exact candidate staging and inspected sibling contract integration |
| EI20 #284 | Genuine simulation-backed admission runner; fixture rehearsal remains separately labeled |
| EI21 #285 | Official exact-source prepare/regression/semantics with registry-selected voting engines |
| EI22 #286 | Independent tested-head review, CI evidence then Machines ledger merge, real finalize |
| EI23 #287 | Immutable admitted payload and deployment receipts; no production publication before its gates |
| EI24 #288 | Simulated commissioning, incident/recovery and requalification evidence |

MQTT companions: [Machines #547](https://github.com/jateeter/RealityEngine_Machines/issues/547) and [CI #1066](https://github.com/jateeter/RealityEngine_CI/issues/1066). Next implement owned Mosquitto service lifecycle and session ACL/TLS fixtures using the existing CI PKI/isolation contracts, then feed this mapper with actual BACnet collector snapshots and test telemetry, disconnect/retirement, replay/retained delivery and recovery. The ChirpStack LoRaWAN application profile is now selected below; gateway/runtime/radio qualification remains separate.

All workstreams remain open until their own evidence and accountable acceptance gates pass. No independent reviewer, certificate or operational permission is invented by this queue.

The [concrete isolated MQTT test plan](mqtt-service-plan.json) pins the image index and ARM64 manifest without downloading either image layers or packages. No broker was found in the existing tool/image inventory. That original proposal remains a historical not-executed plan snapshot. The [separate approval record](mqtt-service-approval.json) records the later explicit owner permission; no approval is inferred from this plan itself.

## Approved live component run

[CI PR #1090](https://github.com/jateeter/RealityEngine_CI/pull/1090) contains the isolated lifecycle/test implementation and portable evidence for **27 passing checks**: TLS1.3 and exact payload delivery; identity/ACL and plaintext/TLS1.2 refusal; actual broker-delivered duplicate, retained, stale and changed quality/unit/owner/epoch refusal; scoped retained absence; broker restart and fresh observation; owned container/network cleanup. Five failed harness attempts remain retained. No shared provider, owner signing key or global trust changed.

The source-bound fixture exercises one synthetic Source-point payload; all 49 mappings remain offline coverage, not a full live feed. The receive cursor is in-memory, not durable consumer recovery. Docker Scout requires login, so vulnerability scanning remains BLOCKED. Live BACnet collector feed, native PE/RE Source ingestion and guarded retirement, rotation/renewal, full-source wire sweep and the selected LoRa gateway/radio profile remain open. Existing admission, certification and EI04–EI24 acceptance requirements are unchanged.

## EI04/EI18 functional role reconciliation

The [explicit project-role bindings](role-bindings.json) now disposition all **19** generic planning roles against actual pinned plant assets. **13** have nominal model bindings; **six remain unbound**: utility-grid, battery-inverter, demand-response-peer, threat-feed, carbon-provider and market-peer. This is a project-functional coverage count, not normative taxonomy completion or role acceptance.

The audit rejects missing/duplicate/unknown role dispositions, wrong generic template IDs, unknown simulator assets and unsupported equivalence claims. It checks the actual PV→inverter topology and prevents reusing the PV-only inverter as a battery inverter without an explicit battery topology link. Storage conversion efficiencies do not silently create a separately controllable battery inverter. PCC is boundary accounting, not proof of a simulated external grid. HVAC, thermal storage and PCC are additional nominal assets not one-to-one replacements for the six missing planning roles. These distinctions identify EI04/EI18 work that a simple “16 assets complete” count concealed.

Role-binding scope is only the pinned BACnet all-assets inventory. Existing utility/mock-peer, threat/risk and carbon components elsewhere in the domain were not assessed for these bindings; six unbound roles do not mean six wholly absent domain implementations. Reuse applicable existing components through explicit source-pinned cross-provider mappings and evidence before declaring a role complete or adding a duplicate simulator.

## Selected LoRa.x.MQTT profile — ChirpStack LoRaWAN

Owner choice is **LoRaWAN through a ChirpStack MQTT integration**. The [pinned profile](chirpstack-profile.json) records the exact upstream Protobuf schema commit/hash and official [MQTT](https://www.chirpstack.io/docs/chirpstack/integrations/mqtt.html) / [event](https://www.chirpstack.io/docs/chirpstack/integrations/events.html) references. The selected input is the JSON application `up` event, not Gateway Bridge RF packets or downlink commands. Application ID, DevEUI, DevAddr, gateway allowlist, session epoch and meter epoch are explicit bindings. Application ID is not JoinEUI/AppEUI.

`scripts/energy_v004/chirpstack_uplink.py` implements the first synthetic application-uplink boundary. Its nine-byte project codec is version + signed int32 watts + uint32 cumulative Wh on project FPort 10; this is not a normative ChirpStack, FSGIM or LoRaWAN measurement codec. It emits only two metric records with kW/kWh units and declared 1 W/1 Wh quantization, never zero-filled missing assets or native Sources. This quantization is not a physical uncertainty budget.

It preserves original event timestamp/RX gateway provenance and distinguishes arrival time; timestamps are not qualified device-capture time. It rejects stale/future/retained/non-synthetic messages, mismatched application/device/address/topic/gateway, unsupported port/codec/length, encrypted join-server contexts, alternative decoded objects, frame replay, counter reset and cumulative-meter rollback before state advancement. Proto3's omitted default frame counter can mean zero only at an unused explicit binding; it never resets an existing counter. Counter/session and meter-epoch recovery remain separate review gates. The replay cursor is in-memory, not restart durability or a proof of network-server identity.

Run `python3 scripts/energy_v004/test_chirpstack_uplink.py`: six offline tests include independent numeric/provenance expectations and adverse mutations. No ChirpStack runtime, LoRaWAN joins/MIC, regional RF plan, physical radio, gateway TLS, native Source ingress or agent actuation is qualified by these tests. No ChirpStack image was installed. Next: exercise these exact `up` envelopes over the owned MQTT TLS lane and prepare the genuine ChirpStack simulation runtime under separately reviewed image/configuration pins. V0.0.3 remains closed.
