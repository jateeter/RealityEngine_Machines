# Offline package verification

Run from the energyInfrastructure package directory:

```bash
python3 tools/verify_package.py --write-summary
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p 'test_verify_package.py'
python3 tools/seal_assets.py
```

The verifier checks source provenance, cloned bytes, issue/dependency/case references, the owner-approved simulation scope, and complete coverage obligations for standards-defined asset templates and simulated required hardware. It checks the recorded readback of published issues offline; it does not contact GitHub or execute any acceptance case. Template libraries and simulators are future EI04/EI18 deliverables, not inferred from coverage-requirement rows.

The ten tests include resealed negative fixtures so semantic rejection is demonstrated independently of checksum mismatch. They run in disposable temporary copies and do not alter the live package.

After intentional reviewed package changes, explicitly regenerate the byte inventory, then verify again:

```bash
python3 tools/seal_assets.py --write
python3 tools/verify_package.py --write-summary
```

Sealing records bytes only; it cannot approve behavior, source rights, security, risk or domain admission. The summary and manifest exclude themselves as documented in the manifest; OS/cache files are excluded. Actual behavioral results, templates and simulator catalogs remain unimplemented until their issues are completed with genuine evidence.

## Generic reference-scope specification

```bash
python3 tools/verify_reference_scope.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p 'test_*.py'
```

The additional ten scope tests reject missing case/standard coverage, unknown roles or topology, generic admission authority, physical hardware prerequisites, normative taxonomy overclaims, untraceable nominal values and fabricated execution. Twenty tests cover package integrity and reference-scope consistency in total. They do not run the 43 behavioral acceptance cases.

## Identity and allocation plan

```bash
python3 tools/build_identity_plan.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p 'test_identity_plan.py'
```

The identity checker verifies all 187 dispositions and current repository name/prefix/window collisions. It plans static windows only; no runtime machine, domain entry, agent, Source or admission evidence is authored. Use explicit `--write` only after reviewing decision/source changes, then reseal the package. The package verifier itself checks local plan reproducibility/consistency; current occupancy scanning requires the command above.


`build_asset_templates.py --write` reproduces the supplemental EI04 catalog from the pinned, hashed public SunSpec JSON snapshot and generic reference roles. Without `--write` it rejects drift, missing models, unsupported normative completion and fabricated simulator/evidence bindings. `test_asset_templates.py` exercises those rejection paths. This does not validate populated operational instances or execute simulations.

`validate_asset_instances.mjs <fixture.json>` validates synthetic generic asset/document bundles against `assets/asset-instance.schema.json` and catalog/reference semantics. Install the repository's locked Node dependencies with the established repository workflow; the validator uses existing Ajv. `node --test tools/test_asset_instances.mjs` from the domain folder exercises structural and semantic rejection paths. The CLI returns nonzero on invalid input. Validation is not simulation execution, engineering review or admission evidence.

`build_reference_instances.py --write` regenerates the three synthetic reference topology fixtures from the declared scenario role/connection/voltage scope and the generic instance fixture. Without `--write` it rejects inventory or content drift. Package verification invokes this reproduction check. Python tests exercise source/fixture drift, and Node instance tests exercise topology semantics. No solver or protocol endpoint executes.

`build_threat_templates.py --write` reproduces the SC16 threat class catalog from the exact OASIS public schema snapshot and checks every local dependency/JSON pointer. `validate_threat_fixture.mjs <fixture.json>` compiles the retained schemas offline and validates the restricted synthetic closed-bundle profile. `test_threat_templates.py` and `test_threat_fixture.mjs` exercise integrity, coverage and invalid object/reference/version paths. See the [profile limits](../assets/threat-classes.md); successful schema validation is not normative or operational assurance.

`build_taxii_templates.py --write` derives project schemas and eleven templates from the exact retained TAXII 2.1 HTML property tables. The no-write check rejects source/output drift. `validate_taxii_fixture.mjs <fixture.json>` validates the restricted synthetic resource set offline, including embedded STIX objects. `test_taxii_templates.py` and `test_taxii_fixture.mjs` cover source integrity, required flags, resource coverage, typed fields and semantic profile rejection. See [source authority and limitations](../assets/taxii-resources.md).

`build_device_templates.py --write` reproduces all DI type templates and declaration/dependency metadata from pinned DI/core NodeSets, retaining scoped identities and modelling rules. `build_fsgim_context.py --write` reproduces the owner-selected Standard 201 context, role/source-class crosswalks and applicability dispositions from pinned supplementary evidence. Both no-write checks reject drift, missing coverage or invented execution/equivalence claims. See [DI limits](../assets/device-types.md) and [FSGIM source authority](../assets/fsgim-integration.md). Neither runs a UA server or SHACL inference engine.

`build_function_bindings.py --write` reproduces four canonical draft FSGIM asset/function projections from the existing context and fixtures. Without `--write` it rejects source/output drift. `validate_function_bindings.mjs <projection.json>` checks source hashes/fixtures, scoped identity, context functions, DI type facets and accounting selections without execution. `test_function_bindings.py` and `test_function_bindings.mjs` cover reproduction and semantic failure cases. See [profile limits](../assets/function-bindings.md).


## EI05 synthetic measurement semantics

[Four source-bound active-power snapshots](../assets/power-snapshots.md) now exercise exact decimal W/kW normalization, net-import-positive signs, selected FSGIM accounting boundaries, timestamp ordering, observation-time freshness and null-preserving quality exclusion. This is offline project-contract validation only. Native property/peer mappings, engineering review, energy/carbon balance, simulated required hardware behavior and corpus admission remain pending; all 43 behavioral cases remain NOT_RUN.


## EI05 offline SunSpec active-power subset

[The selected model 103/203 decoder and register replay](../assets/sunspec-power.md) now connect pinned W/W_SF definitions to draft FSGIM accounting views, preserving signed values, missing-value sentinels and exact decimal scale conversion. This is offline byte-level software evidence only. Secure peer pairs, native status/time mappings, full simulated device behavior, engineering review and admission remain pending; all 43 behavioral cases remain NOT_RUN.


## EI05 offline meter energy intervals

[Selected SunSpec import/export counters and exact interval differences](../assets/meter-energy.md) now provide separate synthetic Wh/kWh quantities linked to the draft facility PCC Meter. Missing data, resets/rollovers, scale changes and stale endpoints never become zero-energy assertions. This is an offline accounting prerequisite; no carbon factor, native peer, complete device simulation or admission is verified. All 43 behavioral cases remain NOT_RUN.


## EI14 synthetic imported-electricity carbon ledger

[The bounded retrospective ledger](../assets/import-carbon-ledger.md) now computes exact energy-weighted imported-electricity emissions/intensity from compatible synthetic meter intervals and factors. Imports/exports remain separate; incompatible, missing or stale inputs cannot become zero intensity. Real providers, uncertainty, storage allocation, trajectories, safety/behavioral acceptance and corpus admission remain pending. All 43 behavioral cases remain NOT_RUN.


## EI14 draft synthetic storage carbon allocation

[The source-bound well-mixed storage pool](../assets/storage-carbon.md) carries synthetic charging emissions through declared charge/discharge conversion losses into delivered energy and remaining inventory, with exact allocation conservation checks. This is a draft retrospective policy, not measured SOC, additional inventory emissions or operational approval. Idle losses, opening-state lineage, uncertainty, durable state, native simulation and acceptance remain pending; all 43 behavioral cases remain NOT_RUN.


## EI14 synthetic revision and trajectory archive

[The source-bound archive](../assets/carbon-trajectories.md) preserves original/corrected synthetic reports and historical snapshot references while keeping forecasts and unadopted target examples separate. Digests check internal consistency, not signatures or real dispatch evidence. Durable history, trusted times, historical meter qualification, actual forecasts/targets, uncertainty, safety and acceptance remain pending; all 43 behavioral cases remain NOT_RUN.


## EI10 draft deterministic proposal rejection

[The REF01 generic storage screen](../assets/proposal-screen.md) rejects selected energy reserve/capacity, power/step/import/export, critical-service, state-quality and revision violations independently of claimed carbon benefit. Passing permits only further simulation under an unapproved generic profile; control remains DENY and no execution path exists. Native authorization, solver/device behavior, concurrency, reviewed envelopes and all 43 behavioral cases remain pending.


## EI07 conservative synthetic risk posture

[The pinned STIX assessment and proposal bridge](../assets/risk-assessment.md) now exercise evidence freshness, applicability/mapping and context revision checks with UNKNOWN/BLOCKED postures only. Unresolved evidence holds discretionary proposals without changing electrical/protection state or granting clearance. Actual feed provenance, risk acceptance, durable incident state, native control and all 43 behavioral acceptance cases remain pending.


## EI13 public implementation review packets

[The bounded review-only source lookup](../assets/public-model-review.md) now prepares exact-source excerpts from selected pinned SunSpec/OPC UA DI material with locators, parent hashes, dependency context and retained license notices. Normative/live/private/operating requests abstain before source text reads. No source is admitted for model use, no index/model answer is created, and authenticated RAG/LLM integration and all 43 behavioral cases remain pending.

## OASIS XML artifact audit

`audit_oasis_archive.py /path/to/private/energyinterop-v1.0-os.zip` verifies the pinned official archive and inventories schema/WSDL imports without extraction, network requests or upstream modification. Six tests cover aliases, external dependencies, digest mismatch, DTD refusal and path escape. See `assets/oasis-xml-implementation-roadmap.md` for the remaining offline closure, authoritative XML peer and independent acceptance tasks. The inventory does not establish schema validity or conformance.

`build_oasis_catalog.py --artifact-map /private/path/artifact-map.json --output /private/path/new-catalog` consumes a JSON array of `{ "url": "https://.../artifact.xsd", "path": "/absolute/private/source.xsd", "sha256": "..." }` records. Supply only explicitly acquired, rights-reviewed source artifacts. It verifies hashes and safe paths, preserves host/path layout and original bytes, and emits an offline XML catalog plus a missing-import report. It performs no acquisition or compilation. Exit 2 means unresolved imports; exit 0 means catalog construction only, never schema qualification. Seven focused tests cover the demonstrated basename-collision failure, explicit aliases and refusal paths. Existing output is never overwritten; partial failed output is retained. Raw artifacts are refused inside the domain package and must not be committed.

## Lifecycle/contact/relay composition

`run_lifecycle_contact_scenarios.py --output /private/path/new-run` executes eight local synthetic scenarios through the actual lifecycle controller, delayed PCC contact model and durable protection latch. It preserves full per-tick traces and reports supporting checks only; all full acceptance cases remain unchanged. `test_simulated_pcc_breaker.py` covers eight contact/interlock behaviors. See `assets/lifecycle-contact-integration.md` for the separate series-contact/PCC feedback semantics and remaining electrical-model/network/engine/review limits.

`build_storage_carbon.py --write` now reproduces both the legacy 1.0 allocation and an opt-in draft 1.1 fixture with explicit idle-loss and grid-auxiliary buckets. `verify_storage_loss_oracle.py` executes the actual Node evaluator and checks its fixture with an independent Python Fraction oracle. `test_storage_carbon_losses.mjs` adds 16 arithmetic/refusal tests; the combined legacy/new suite has 62 tests. This is retrospective synthetic arithmetic only: untraced opening inventory remains refused and AC30 stays blocked.

`build_storage_continuation.py --write` reproduces a known-empty synthetic history and a hash-bound nonempty checkpoint. `evaluate_storage_continuation.mjs <continuation.json>` replays the actual history plus current withdrawals, refuses fabricated/reused origins and reports period changes separately. `verify_storage_continuation_oracle.py` independently checks the fixture with Python Fraction arithmetic. Twenty-one Node tests and three fixture tests cover the new contract, and package verification reproduces its inputs. This is draft retrospective lineage only, not physical/source approval or a new AC30 pass.

`build_storage_device_opening.py --write` reproduces the four source-bound meter/history/profile fixtures for optional shared device initialization. `verify_bound_storage_opening.py --output /private/path/new-run` executes actual state-bound charge/discharge/idle operations through SQLite persistence, reopens/replays the journal, projects carried carbon and checks an independent Fraction oracle. `test_bound_storage_opening.mjs` covers initialization, guard retention, source/factor substitution, restore and unknown telemetry; `test_storage_device_opening.py` covers fixture drift and durable restart/idempotency. See `assets/storage-device-opening.md`. This optional mode uses declared synthetic source handoff/factors and cannot complete AC30 or grant admission.

`run_bound_storage_provider.py --test-only --output /private/path/new-run --ci-root <CI> --localai-root <localAIStack>` joins the initialized SQLite scenario to the existing pinned TLS 1.3 factor provider. It preserves the request before acquisition, refuses eight altered responses, verifies healthy reads before/after and checks that acquisition/evaluation did not mutate the plant. It reuses the independent device/Fraction oracle. Two Python boundary tests and two actual Node-worker tests cover request/journal preservation and early refusal of legacy opening state. This is a task-local synthetic authenticated source, not a production identity/rights approval or full acceptance case.

`run_authenticated_storage_opening.py --test-only --output /private/path/new-run --ci-root <CI> --localai-root <localAIStack>` authenticates and validates a nonce/run/source-bound opening snapshot before creating the SQLite device, then runs the authenticated factor-provider composition. The receiver's evidence byte commitment is persisted in the journal; it is not an authority flag or offline reauthentication proof. Five Python contract tests cover altered/replayed scope and endpoint restrictions; two Node tests cover evidence persistence and refusal of self-declared authority. Actual execution additionally exercises both peer-role refusals, all opening mutations and the existing provider/device oracle. See `assets/storage-device-opening.md` for the distinct transport-authentication versus historical-sensing limits.

`verify_initialized_storage_holds.py --output <new-private-directory>` retains four actual SQLite restart/hold scenarios for the initialized storage path. It checks stale and current token refusals, exact replay, unchanged observations and retained opening initialization. See `assets/storage-device-opening.md`; these supporting checks do not run the native governed control workflow or promote acceptance cases.

`run_native_protection_peer.py --test-only --initialized-storage --output <new-private-directory> --cpp-root <C++> --ci-root <CI> --localai-root <localAIStack>` exercises the trusted fixed initialized ramp through actual C++ qualification, signed mTLS protection sampling and durable authority/plant fences. It retains private task PKI, stores and returned journal/readback evidence; do not publish its private PKI directory. See `assets/storage-device-opening.md` for the separate synthetic qualification-meter and acceptance limits.

`prepared_storage_adapter.py` separates the expensive pure initialized solve from the short protected/authorized commit. Prepared state is private, in memory and one use; the commit compares the complete journal prefix, checks all sealed source bytes and preserves both protection/native checks and authority/plant lock order. `test_prepared_storage_adapter.py` covers preparation without mutation, restart, stale-prefix refusal, command/source substitution, late protection and authorization rollback, and source change after tentative update.

`run_native_protection_peer.py --test-only --initialized-storage --shared-plant-stream --output <new-private-directory> ...` joins qualification and protection to the same captured SQLite plant state, then projects its committed journal through authenticated synthetic factors and an independent Fraction oracle. `test_shared_plant_stream.py` covers meter, protection quantity, run/prefix/state and accounting endpoint substitution. See `assets/storage-device-opening.md` for the trusted collector association and separate generic voltage/frequency channel limits.

`run_shared_voter_control.py --test-only` accepts the same explicit cached dependency/root arguments as `run_authenticated_voter_workers.py` and a new private `--work-dir`. It builds the 26-case validity prerequisite and actual Lisp/Scala workers, then composes all three native gates with shared plant control/accounting. Member coverage and equality are checked at every command boundary; followers and deployed quorum are not claimed. See `assets/storage-device-opening.md`.

`run_follower_classifier.py --test-only` builds isolated Rust/Go native classifier probes from clean source archives with cached/offline dependencies and compares the 102 authored classifier/retention cases against fresh C++/Lisp/Scala results. Followers never vote; voter disagreement is not-compared, while follower differences are explicit failures. The Rust probe uses its in-process router and the Go probe its native engine, without listeners or peer traffic. This verifies a classifier slice only: native control/lease, PE and full follower release qualification stay NOT_RUN.

`run_shared_frame_followers.py --test-only` takes externally committed SHA256 hashes for a retained shared three-runtime report and inbox, verifies stored signed readings retrospectively, and reconstructs each native source vector using the current pinned public projector/oracle. Current dependency bytes and complete source receipt/member coverage must match. Fresh C++/Lisp/Scala and isolated Rust/Go classifier builds then consume those exact frames. The replay does not reauthenticate a current peer or restore permissions/leases; native-control and full PE follower parity remain NOT_RUN. Reading/projection audit files stay in a private reconstruction directory beside the comparison output.

[Native perception/follower slices](../assets/perception-follower-slices.md) describe the isolated eight-case lifecycle comparison and the historical signed-frame PE-to-RE handoff, with explicit qualification limits.

[Native authority faults at command use](../assets/native-authority-command-boundary.md) add explicit elapsed native lease and live durable-owner revocation probes to the shared three-runtime simulated plant runner.

[Native follower validity gates](../assets/follower-validity-gates.md) compare the local 26-case lease/owner/source gate profile, separately from authenticated follower ingress.
