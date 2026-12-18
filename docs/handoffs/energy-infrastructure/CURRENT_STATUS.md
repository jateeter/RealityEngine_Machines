# Energy-infrastructure — current release reconciliation

As of 18 December 2026; reviewed Machines source `213120234c6d2ad8c52bc983bd1fdce3531a1b51`.
This is the current documentation overlay. It supersedes present-tense status claims in older factory documents without modifying their hash-bound bytes, signed contracts or receipts. It grants no execution, acceptance, certification or admission authority.

## Clean V0.0.3 boundary

The [recorded owner milestone ruling](https://github.com/jateeter/RealityEngine_CI/pull/952#issuecomment-7353384086) moved unfinished energyInfrastructure EI04–EI24 to **release-v0.0.4**. EI01–EI03 remain closed on release-v0.0.3. The current request to reconcile for a clean V0.0.3 does not itself reverse that ruling or make the entire new domain a V0.0.3 release prerequisite.

V0.0.3 can accurately describe a published factory baseline and an accepted **nominal proof of the domain-acceptance workflow**, including a separately labeled TEST_ONLY admission rehearsal. It cannot describe energy-infrastructure as generally accepted, certified, deployed or admitted. This reconciliation is not a suite release decision; other release gates remain with CI's release roadmap.

## Evidence and coverage

| Area | Current conclusion | Evidence / remaining boundary |
| --- | --- | --- |
| Genuine nominal AC01 execution | PASS, accepted by author/owner for nominal workflow proof only | [Run](ac01-reviewed-nominal-run.md), [acceptance](ac01-nominal-acceptance-and-baseline.md); all continuing conditions retained |
| AC01 acceptance baseline | One scoped acceptance; zero general passes added | [Separate baseline](ac01-nominal-workflow-proof-baseline.json); canonical 43-case baseline unchanged |
| Other 42 cases | Not accepted by the nominal receipt | Historical subset runs exist; NOT_RUN in the frozen general baseline is not a claim that no component or subset ever executed |
| Admission workflow rehearsal | Positive path and negative refusal guards verified | [TEST_ONLY rehearsal](ac01-test-only-admission-rehearsal.md); native/forge/review fixtures, no production approval |
| Machine corpus | 187 original clones retained; one extension candidate authored | [Identity plan](../../../machine_factory/domains/energyInfrastructure/identity-decision.json); full adaptation, canonical staging and composition remain open |
| BACnet assets | All 16 declared nominal kinds modeled; bounded native Source/control/readback and later adapter evidence | [Model inventory](../../../machine_factory/domains/energyInfrastructure/documents/integrations/bacnet-nominal-model-inventory.md), [CI current backlog](https://github.com/jateeter/RealityEngine_CI/blob/main/docs/BACNET_REMAINING_WORK.md); no blanket class/mode/protocol qualification |
| Live specialists | Recorded task-owned live A2A advisory results exist | [Qualification record](../../../machine_factory/domains/energyInfrastructure/agent-candidates/energy-advisory/live-qualification.json); full operating-loop reliability, release trust enrollment and capability certification remain separate |
| Standards/templates | Substantial partial public-model mappings; complete class/simulator coverage unverified | FSGIM umbrella, owner-selected BACnet surrogate and BEDES/BuildingSync; formal FSGIM access does not block bounded implementation |
| Electricity carbon intensity | Uncomputed in accepted AC01 | Qualified factor provenance, accounting boundaries, temporal/geographic policy, revisions and reviewed metric execution remain open |
| RAG | Inventories, provenance and bounded lookup safeguards exist | Rights-approved production indexing/retrieval and scoped leakage/injection/lifecycle qualification remain open |
| Certification and production admission | Not performed | Author/owner acceptance is not independent engineering review; fixture finalize is not real finalize |

The [machine-readable overlay](current-status.json) lists all 43 cases and 24 EI workstreams. It separates recorded GitHub issue state from implementation and acceptance evidence; an OPEN issue does not imply no implementation exists. Its evidence hashes bind this snapshot to the retained packets. Endpoint health is not rechecked by a documentation reconciliation.

The [documentation index](documentation-index.json) classifies every factory and handoff Markdown document, with byte hashes and a common current-status destination. A document remaining intact is deliberate evidence preservation, not an unresolved competing status claim.

## Reconciliation of older documents

| Historical document or claim | Current interpretation |
| --- | --- |
| Factory STATUS.md: R08 execution, C05-P06/P07 and owner disposition pending | Superseded for the accepted nominal workflow-proof scope by the genuine run, owner receipt and separate baseline above. This does not close broader engineering/dependency conditions. |
| PACKAGE_STATUS.md / WORKPLAN.md: no cases run, operational components unimplemented | Dated planning snapshots, superseded by later scoped execution evidence. Read frozen general NOT_RUN statuses as baseline classifications, not a complete execution history. |
| WORKPLAN.md: C++/LSP/Scala voters and Rust follower | Obsolete prose. Current shared policy has C++, LSP, Scala, Rust and Go voters; Manager remains nonvoting. Recorded reference-core calls do not qualify today's deployed engines. Derive actual run membership from the instance registry and current CI contract. |
| Frozen evidence-reconciliation.json: no complete AC01 support | Historical assessment before the reviewed nominal run; still useful for original evidence lineage, not the current AC01 nominal disposition. |
| Old class counts (46/47) | Historical inventory snapshots. Current offline package verifier counts 50 standards; counts do not establish full normative coverage. |
| Early BACnet documents: storage-only MCP or specialists on hold | Dated scope: later per-asset adapter/gateway and live advisory records supersede those statements only to their demonstrated extent. Full live specialist operating qualification remains open. |
| Twelve OPEN execution/dependency requirements | Historical condition ledger remains unchanged. Later scoped evidence/dispositions must be joined explicitly; neither all twelve still pending nor all twelve satisfied may be inferred from that old heading. |
| Old OpenClaw runtime-health statements or task endpoint URLs | Historical execution context; not a current service availability assertion. |

Do not rewrite signed or hash-bound evidence to make it appear current. New status is additive here. The 187 clones, canonical cases, old review statements, private signing material, trust policies and raw failed-run records remain unchanged.

## Remaining work and release handling

1. Keep EI04–EI24 and umbrella #264 on V0.0.4 under the existing ruling. Complete per-class templates/simulators, adapted machine composition, reviewed Source allocations and exact candidate staging there.
2. Reconcile each remaining acceptance case against actual supporting runs; retain failures and require accountable dispositions before any general acceptance promotion. Include off-nominal security, recovery, metrology and carbon-factor/revision cases.
3. Complete the live specialist → independent authorization → BACnet execution/readback operating loop, managed cold-start and fresh current-source native integration. No automatic retry or restored authority follows from uncertain state.
4. Qualify standards capabilities through MCP/A2A integrations. SOAP/WSDL/XML qualification is conditional on a selected peer; a native general-purpose toolchain is not required. MQTT TLS, owned simulator/services, LoRa.x.MQTT and possible BACnet wrapper remain V0.0.4 (#547 / CI#1066).
5. Obtain independent organizational capability/review evidence and execute the genuine production admission procedure only when its prerequisites pass. Publish CI evidence first, Machines tested-head ledger second, then real finalize; deployment and commissioning remain separate gates.
6. For V0.0.3 release notes, use: “Energy-infrastructure factory baseline and accepted nominal domain-acceptance workflow proof; full domain acceptance and production admission deferred to V0.0.4.” Do not infer that V0.0.3 itself has shipped.

## Verification

Run the following read-only checks from the repository root:

```bash
python3 scripts/verify-energy-current-status.py
python3 scripts/verify-energy-handoff.py
python3 scripts/verify-ac01-nominal-run.py
python3 scripts/verify-ac01-nominal-acceptance.py
python3 scripts/materialize-ac01-nominal-baseline.py
python3 scripts/verify-energy-test-admission.py
python3 machine_factory/domains/energyInfrastructure/tools/verify_package.py
```

Passing these checks establishes documentation consistency and retained evidence integrity, not new behavioral execution or approval.
