# Draft synthetic storage carbon allocation

The [reproducible input](storage-carbon-allocation.json) and [evaluator](../tools/evaluate_storage_carbon.mjs) extend EI14 with a bounded, retrospective storage accounting policy. Charging emissions come from the [exact synthetic imported-electricity ledger](import-carbon-ledger.md). The selected asset must be the draft FSGIM STORAGE_AC primary with separate inactive Load/Generator projections and its existing OPC UA DI source type facet. This does not instantiate equipment or assert normative FSGIM properties, a standards-approved allocation method, physical SOC or operational feasibility.

## Explicit policy and source boundaries

Only an explicitly known-empty **synthetic** initial inventory is supported. Unknown inventory cannot silently become empty or zero-carbon; nonzero opening inventories need traceable opening energy/carbon and are deferred. Source-ledger bytes are hash-bound, and that ledger's complete meter/factor compatibility, quality, time and continuity checks must pass. An unknown source ledger cannot supply zero-carbon charging.

Each charge allocation names a source ledger row and its exact interval end. Declared AC charging input must be positive and cannot exceed that row's imported energy. Stored energy must be positive and no greater than charging input; the difference is declared charge conversion loss. The source row's own factor determines charging emissions, rather than the two-row ledger's overall weighted factor. This is an explicit synthetic allocation of part of the meter import, not a measured feeder-to-battery flow. Source-budget checks apply within this evaluation only; durable cross-ledger allocation uniqueness is not implemented.

The project policy assumes a well-mixed stored-energy/carbon pool and carries **all** charging emissions, including emissions associated with conversion losses, to delivered energy. A charge adds stored energy and the emissions of its full AC input to the pool. A discharge removes a declared positive stored-energy quantity and its proportional share of carried emissions. Positive delivered AC energy cannot exceed removed energy; the difference is declared discharge conversion loss. All emissions removed from the pool are allocated to delivered AC energy. This choice raises delivered intensity when losses occur; it is a draft allocation convention requiring review, not a claim about physical carbon mass in a battery.

Events are strictly chronological, cannot occur after the explicit allocation evaluation time, and cannot be used for dispatch. The source ledger must have been evaluated no later than that evaluation. Retrospective source factors may have been published after charging; these records do not prove what was known when a device acted. No physical ramp, reserve, power or duration constraint is checked.

## Independent synthetic oracle

| Event | AC energy | Stored-energy change | Allocated charging/discharge emissions |
| --- | ---: | ---: | ---: |
| Charge from interval 1 at 100 gCO2e/kWh | 1 kWh input | +0.9 kWh | +100 gCO2e to pool |
| Charge from interval 2 at 400 gCO2e/kWh | 1 kWh input | +0.8 kWh | +400 gCO2e to pool |
| Partial discharge | 0.68 kWh delivered | -0.85 kWh | 250 gCO2e to delivery |

Final pool: 0.85 kWh and 250 gCO2e. Declared charge losses total 0.3 kWh and discharge losses 0.17 kWh. Thus 2 kWh input = 0.68 delivered + 0.85 remaining + 0.3 charge loss + 0.17 discharge loss. Allocated charging emissions of 500 gCO2e equal 250 delivered + 250 remaining. Delivered intensity is exactly `6250/17` gCO2e/kWh, not intrinsically zero. Reduced integer rationals preserve repeating ratios and tiny decimal allocations without floating-point rounding.

These are **allocation** conservation checks on declared synthetic inputs, not a physical microgrid or battery balance. The 500 gCO2e is already part of the upstream imported-electricity emissions ledger: carried/discharged amounts must not be added to that source inventory as newly emitted mass. The result fixes `additionalInventoryEmissions` to false and returns source hash, storage identity, policy, event/source-row lineage and final pool quantities. No export or avoided-emissions credit is applied.

## Reproduction and limits

```bash
python3 tools/build_storage_carbon.py --write
python3 tools/build_storage_carbon.py
node tools/evaluate_storage_carbon.mjs assets/storage-carbon-allocation.json
node --test tools/test_storage_carbon.mjs
```

Tests cover mixed charging factors, partial/full depletion, multiple withdrawals, lossless and tiny quantities, exact energy/emissions allocation, unknown sources, overdraw, invalid initial state, energy creation, chronology and false execution claims. Invalid inputs throw before a successful result, without mutating files or devices. A charge-only pool has no delivered intensity; full depletion removes carried emissions exactly.

The version 1.0 policy rejects idle/self-discharge/auxiliary loss events; the separate opt-in 1.1 policy below adds explicit idle and grid-auxiliary allocation only. Unknown/nonempty opening state, changing capacity/SOC/efficiency, degradation, dispatch feasibility, uncertainty, durable state/revision receipts, real provider inputs and native simulated device behavior remain pending. Neither draft policy has independent engineering/accounting approval. These arithmetic fixtures execute none of the 43 full behavioral acceptance cases; control stays DENY and corpus admission NOT_PERFORMED. All required hardware remains simulated and generic/template assets remain permitted in every case.

## Opt-in draft 1.1 idle and auxiliary accounting

The separate `storage-carbon-loss-allocation.json` fixture explicitly selects schema version 1.1.0 and policy `DRAFT_WELL_MIXED_POOL_EXPLICIT_IDLE_AUXILIARY_LOSSES`. Version 1.0 and its original policy retain their original behavior and reject the new event types. These project allocation policies remain unapproved; they are not attributed to a normative standard.

`IDLE_LOSS_ALLOCATION` removes declared stored energy and its proportional carried emissions into a separately reported idle-loss bucket. Full idle depletion therefore leaves neither free carbon nor stranded emissions in an empty pool. `AUXILIARY_IMPORT_ALLOCATION` assigns imported energy/emissions directly to auxiliary use; it never increases battery inventory. Charge and auxiliary allocations share the exact source-row import budget. They may share an interval-end timestamp only when both are import splits from that same source row; withdrawals and losses still require distinct chronological times. Each step declares its allocation destination.

The synthetic example allocates 1.9 kWh and 490 gCO2e to charging, plus 0.1 kWh and 10 gCO2e to auxiliary use. An idle loss removes 0.805 kWh and 245 gCO2e. The remaining 0.805 kWh delivers 0.644 kWh with 245 gCO2e, giving exactly `8750/23` gCO2e/kWh. Charge/discharge conversion losses are 0.29/0.161 kWh. Thus 2 kWh equals 0.644 delivered + 0.805 idle + 0.29 charge loss + 0.161 discharge loss + 0.1 auxiliary. The original 500 gCO2e is allocated once across delivery (245), idle (245) and auxiliary use (10). None is added again as newly emitted inventory mass.

`verify_storage_loss_oracle.py` executes the actual Node evaluator and checks those quantities with an independent Python Fraction closed-form oracle. The retained supporting receipt is `acceptance/storage-loss-arithmetic.json`. Six fixture reproduction/drift tests and 62 combined legacy/new arithmetic tests cover the opt-in policy, overdraw, tied-import order independence, full idle depletion and refusal of untraced opening energy.

This closes the draft arithmetic gap for explicit idle and grid-supplied auxiliary buckets only. Unknown/nonempty opening lineage, auxiliary demand supplied from stored energy, measured/durable loss events, approved policy/uncertainty and the actual provider/device/engine join remain unresolved. AC30 is still blocked; no full acceptance disposition or corpus admission changes. Static source-ledger arithmetic is not requested-vintage provider qualification.

## Replay-bound nonempty opening checkpoint

`build_storage_continuation.py --write` reproduces a known-empty synthetic charging history and a separate `storage-carbon-continuation.json` input. `evaluate_storage_continuation.mjs` verifies the exact allowlisted history bytes, replays that history through the existing 1.1 allocator, and compares the declared opening energy/carbon with the computed result. The history and current period must share the same source-ledger hash, storage asset, draft policy and authority limits. A raw hash is a byte commitment, not source approval. A continuation cannot recursively substitute another continuation for the known-empty origin.

The current period starts strictly after the historical evaluation checkpoint and supports discharge and idle loss only. It replays the combined history/current sequence to enforce the existing budget, chronology and globally unique event identities, then reports current-period changes separately from historical totals. New charging or grid auxiliary imports require a separate source-period contract and are refused here. Unknown origins and unsupported opening claims remain refused; they do not become zero-carbon balances.

The generic history charges 1.7 kWh with 500 gCO2e. A subsequent 0.17 kWh idle loss receives 50 gCO2e. A 0.765 kWh stored-energy withdrawal delivers 0.612 kWh with 225 gCO2e and incurs 0.153 kWh conversion loss. The remaining pool is 0.765 kWh with 225 gCO2e. The period independently reconciles 1.7 = 0.17 + 0.612 + 0.153 + 0.765 kWh and 500 = 50 + 225 + 225 gCO2e. Historical delivery totals are not counted as current-period deliveries.

`verify_storage_continuation_oracle.py` executes the actual evaluator and checks the declared fixture with an independent Python Fraction closed-form calculation. Its supporting receipt is `acceptance/storage-opening-lineage-arithmetic.json`. Twenty-one Node tests include valid period separation, full idle depletion, false energy/carbon, changed source/asset/time, event identity replay, unsupported new imports and rehashed invalid histories. Three Python tests verify fixture reproduction and drift. Package verification checks both fixture byte sequences.

This establishes draft retrospective accounting lineage for the declared synthetic dataset. It does not establish the physical opening SOC or connect the native storage simulator's separate initial 5 kWh state to this 1.7 kWh accounting checkpoint. The history is not a signed meter/device receipt or a requested-vintage provider approval. Physical/source lineage, measured/durable losses, stored-energy auxiliary demand, policy/uncertainty review and the provider/device/native-engine join remain open. AC30 and domain admission remain blocked.
