# Local lifecycle, delayed PCC contact and durable protection join

This TEST_ONLY harness composes the actual `MicrogridLifecycle`, `SimulatedPccBreaker` and SQLite-backed `DurableProtection` implementations. It replaces manually asserted PCC position and trip flags at this composition boundary: the lifecycle consumes the delayed contact model's readback and the relay's actual evaluated durable trip latch. The lifecycle component's own standalone result still declares its original narrower scope; the harness receipt identifies the composition explicitly.

The PCC contact starts OPEN. A CLOSE intent schedules a later contact transition; it cannot by itself establish CONNECTED. OPEN similarly has an explicit generic latency. The local simulated coil interlock is checked again at completion and cancels pending close when utility permission, phase window, sensor quality or protection health is lost. KEEP_CLOSED cannot create a closed position. Repeated intents do not postpone a pending transition. STUCK_OPEN and STUCK_CLOSED preserve the observed contact rather than inventing successful motion.

The durable relay's protective series contact is modeled separately from the PCC contact. A latched trip makes effective isolation OPEN while the PCC contact can remain CLOSED until its commanded open latency has elapsed. This distinction prevents a protection trip demand from masquerading as PCC contact feedback. The protective series-contact timing is idealized and unqualified; there is no claim of a physical relay or measured interrupting time.

Actual execution covers eight scenarios: planned island, outage without AI/network, local trip without AI/network followed by relay restart, stuck-closed PCC, stuck-open PCC, revoked permission during pending close, phase-window loss during pending close and explicitly unsupported black start. Each scenario retains full per-tick stimuli, relay results, contact-before-intent, lifecycle intent and contact-after-intent. Expected observations are declared by scenario checks and remain pending independent review. `acceptance/lifecycle-contact-execution.json` publishes only supporting summaries, source/profile hashes and trace hashes. No AC01–AC05 disposition changes.

All numeric latency parameters in `generic-pcc-breaker-model.json` are explicit generic scenario assumptions, not limits prescribed by a standard or OEM. The component sits at a project-defined FSGIM facility/PCC boundary and does not claim a normative device-class taxonomy. Sensor voltage/frequency, nominal phase offsets, reserve and critical service remain scripted assertions. The idle storage/load balance is a generic relay input fixture; it is not an island load-flow or endurance simulation. There is no electrical transient solver, authenticated network peer, native-engine workflow join, production identity, commissioning approval or physical operation.

Run with a new private output directory outside the domain package:

```bash
python3 tools/run_lifecycle_contact_scenarios.py --output /private/path/new-lifecycle-run
```

Eight focused contact-model tests cover delayed readback, in-flight permission loss, latched series protection, both stuck modes, repeated-intent timing, OPEN cancellation and command sequencing. Existing lifecycle and durable relay tests remain applicable. This advances EI06/EI16/EI18 supporting integration and leaves full acceptance and domain admission blocked.
