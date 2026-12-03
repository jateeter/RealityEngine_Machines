# Shared simulated-device and carbon initialization

The optional `TEST_ONLY_REPLAY_BOUND_INITIALIZATION` mode replaces separate assumed opening values within its test path. One sealed profile derives 3.6 kWh and 400 gCO2e from four 1 kWh synthetic charging allocations at efficiency 0.9. Its meter history imports 1.5 kWh per interval: 1 kWh charges storage and 0.5 kWh supplies the declared residual facility demand. Storage therefore receives 400 gCO2e of the 600 gCO2e source ledger, without allocating the same import twice.

The opening meter interval, source ledger, known-empty allocation history and profile are reproduced by `build_storage_device_opening.py`; package verification checks all four. They use the device's selected REF01 projection, storage asset and PCC boundary. The component derives its energy, previous charge rate, observed clock and counters from this profile, then verifies that its complete generated SunSpec packet equals the history's final packet. The new 3.6 kWh scenario satisfies the existing 3 kWh reserve. The model's existing power, ramp, capacity and reserve guards remain active.

The pre-opening history is declared synthetic commissioning accounting. It does not prove that the operational controller executed charging from empty below its reserve or authenticate a sensor handoff. The profile fixes that limitation explicitly. Generic simulated assets are sufficient; real hardware is not required for this workplan.

## Journal and persistence contract

An explicit selector contains only its kind, fixed allowlisted profile path and exact profile SHA256. It cannot provide arbitrary opening energy/carbon, change the operating policy or reset an existing device. No initialization fields are accepted in a discretionary STEP command. Legacy unknown-opening scenarios retain their original 5 kWh behavior and null carbon; they are not silently relabeled as initialized.

A selected checkpoint produces journal schema 1.1 with the selector bound into its header and hash chain. Restore reconstructs the same opening profile and compares the complete header and every event receipt. A version-1.0 journal cannot claim initialized status through a null selector. The private SQLite store accepts the same selector only during explicit create, persists it in the journal and reconstructs it on reopen. Existing/partial stores are never reseeded automatically. This adds no second writable database or distributed transaction.

## Actual local execution

The scenario first ramps from the historical -4 kW charge to -1 kW, then discharges at 1 kW, idles and charges at -2 kW. Each accepted 15-minute operation produces actual simulator readback, meter-counter deltas and a state-bound journal receipt. Closing energy is exactly 3.9625 kWh. Charge/discharge conversion losses are 0.075/0.0625 kWh. With the declared 100 gCO2e/kWh factors, new charging receives 75 gCO2e, delivery receives `625/18` gCO2e and remaining inventory carries `7925/18` gCO2e. Thus 400 + 75 equals delivered plus remaining mass. These amounts are allocations of imported-electricity emissions, not additional inventory emissions.

`evaluate_initialized_journal_storage.mjs` requires the predeclared factor-request commitment before allocating. Changed factor values/revisions, a different journal head or changed opening selector are refused. The local fixture uses in-memory synthetic factors, not an authenticated provider acquisition. Current unknown telemetry remains null/UNKNOWN; a historical allocation is explicitly dated and cannot substitute for current sensing. Idle self-discharge, stored-energy auxiliary demand and measured loss dynamics are not modeled here.

Run the SQLite-backed scenario and independent Python Fraction oracle into a new private directory:

```bash
python3 tools/verify_bound_storage_opening.py --output /private/path/new-bound-opening-run
```

The run retains the SQLite store, journal, device receipts, projection and a source-pinned report. It checks restart/idempotent replay and independently reconciles opening energy/carbon, closing device state, delivered/carried emissions and conversion losses. A Node-only path is `node tools/run_bound_storage_opening.mjs`; a retained journal can be projected with `--evaluate-journal <file>`. These are actual local software executions, not a complete AC30 or domain admission receipt.

Engineering/source handoff approval, authenticated provider and sensor composition, measured/durable non-conversion losses, stored-energy auxiliary use, uncertainty and the governed native-engine/control path remain open. All outputs deny operational authority. The optional initialized path advances EI14/EI18; all 43 full-case dispositions remain separate.

## Authenticated factor-provider acquisition

`run_bound_storage_provider.py --test-only --output /private/path/new-provider-run --ci-root <CI-checkout> --localai-root <localAIStack-checkout>` executes the initialized SQLite device and obtains its factors over the existing pinned mTLS provider channel. It creates only task-owned loopback peers and private CI-issued certificates. TLS 1.3, permitted cipher/group and both peer certificate pins are checked by the shared transport implementation. The identity is a task-local synthetic provider, not a production provider allowlist or license approval.

The worker reconstructs the initialized journal and captures the expected factor request before fetching the response. Legacy unknown-opening journals are refused before acquisition. The provider may return only factors; it cannot replace the journal or predeclared request. The actual run reads a healthy response, refuses eight changed responses (revision, value, geography, event binding, coverage, injected request, rights and unknown intensity), then accepts a fresh unchanged healthy response. Each exchange retains transport evidence, response-body hash and evaluation result. Provider evaluation must leave the persisted plant journal unchanged, and the existing independent Fraction oracle still checks the final energy/carbon balances.

This closes the local synthetic factor-channel join for the initialized scenario. The pre-opening meter handoff remains a declared fixture, and the governed native control/actor workflow, non-conversion losses, auxiliary demand, uncertainty and engineering/source approval remain open. This channel is the project JSON/HTTPS binding, not an OASIS XML or complete CTS conformance claim. No full AC30 or other acceptance disposition is promoted.

## Opening-checkpoint transport gate before initialization

`run_authenticated_storage_opening.py --test-only --output /private/path/new-opening-run --ci-root <CI> --localai-root <localAIStack>` composes a separate authenticated opening source with the factor-provider scenario. Before any plant store is created, the receiver captures the expected run, fresh random nonce, sealed source-manifest/profile commitments and exact asset/boundary/snapshot digest. It sends that request as bounded JSON over pinned TLS 1.3 to the project `/opening-checkpoint` POST resource. The source validates the request bytes; the receiver checks both peer pins and the response against its predeclared commitments. A peer response cannot replace the trusted expectation or grant operational authority.

The scenario compares a healthy response, refuses ten altered responses (old nonce, other run, manifest, profile path, history, asset, boundary, energy, carbon and meter bytes), refuses a different source certificate and a different consumer certificate, then compares a fresh healthy response. All refused candidates occur while the plant directory does not exist. Only the final matching checkpoint supplies the selector to explicit SQLite create. Its retained receiver-evidence SHA256 is bound into the journal header and opening receipt as `handoffEvidenceSHA256`, and survives reconstruction.

This authenticates the current transfer of a declared synthetic checkpoint. It does not authenticate the earlier commissioning measurements or turn a task-local CI-issued identity into production source approval. The core simulator stores a byte commitment; a hash is neither authentication authority nor a transferable signed receipt, and core replay performs no network reauthentication. Accordingly, the standalone device oracle retains its narrower authentication scope. The composite report separately records measured `openingHandoffTransportAuthenticated`, false `openingHistoricalSensingAuthenticated`, and the evidence-to-journal binding. No initialization or replay flag can grant operational authority.

The existing factor GET resource and offline initialization path retain their behavior. POST requests are limited to the opening resource and 16 KiB; consumer pin checking occurs before reading the opening body. Factor acquisition then uses its distinct provider channel, with the existing eight response refusals and independent device/carbon oracle. Private PKI, requests/responses, receiver traces and SQLite state remain outside source. This is project JSON/HTTPS, not an OASIS XML/CTS conformance claim. Native governed control, modeled non-conversion/auxiliary losses, uncertainty and independent engineering/source approval remain open; AC30 and admission are not promoted.

### Initialized durable holds

`verify_initialized_storage_holds.py --output <new-private-directory>` runs four independent initialized SQLite stores with protection blocked, unknown risk, unknown telemetry, and expired telemetry. Each first applies a state-bound charge, persists the hold, reopens the store, and attempts commands with both an old state token and a current state token. Both commands must be refused; replay must be idempotent. A second reopen must preserve the opening evidence, observation and meter bytes. The current token cannot bypass a hold. These are retained synthetic supporting checks, without native control, online opening authentication, AC30 promotion or domain admission.
