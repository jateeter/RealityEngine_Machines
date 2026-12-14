# Designing, Developing and Deploying a New Domain: AI Governance Regime

*Running example: `machine_factory/domains/ai-governance-regime` (RealityEngine_Machines HEAD d020754, 2026-12-13). Package 0.2.0, lifecycle **CANDIDATES_BUILT_NOT_ADMITTED**. The owner designated this domain the **proof of workflow for new domain production** (GOV-SD-02). Its PACKAGE_STATUS.md is a ten-step table that later domains follow, and each step records what it consumed, what it produced and how it was verified.*

## 0. What makes this domain different

The domain is the **organizational wrapper** around the RealityEngine. It turns governance obligations into machines and documents: impact assessments, AI bills of materials, quorum-approved rule epochs, runtime watchdogs, egress transparency and auditor evidence packs.

It is also **reflexive**. Its workflows govern the corpus's own lifecycle:

- **W1** governs domain admission (`approve-domain.sh prepare/finalize`);
- **W2** governs rule-epoch promotion (`deploy`);
- **W7** governs the annual recertification of every admitted domain.

So the domain is built by the same pipeline it will later supervise. Its gap analysis names the risk directly: a bug in rule-epoch promotion or the quorum monitor could stop an organization from deploying an emergency patch. That is why break-glass (GOV15) and key revocation (GOV17) were added.

## 1. Design

### Step 1. Intake: receive, preserve, index, review (done 2026-11-20; addendum 2026-11-28)

- **Received files.** The owner placed 14 files in the factory on 2026-11-20:
  - the specification;
  - the gap analysis;
  - the hardening transition rules;
  - an 8-week resolution workplan;
  - two received corpora of 312 and 315 machines;
  - SHACL shapes;
  - an ISO/IEC 42001 Statement of Applicability template.

  Three more files arrived on 2026-11-28. Every file is kept **byte for byte**, renamed but never edited, and hashed in `admission-source-manifest.json`.
- **`tools/verify_package.py`** proves the received files are unchanged and that the corpora are consistent (315 ⊇ 312).
- **Review queue.** `REVIEW_QUEUE.md` opened findings GOV-R01 onward; 37 are recorded so far. Intake does not judge semantics; it records what must be settled before conversion.

### Step 2. Scope: owner decisions (decided 2026-11-25)

There are 32 recorded owner decisions (GOV-SD-01–32). The ones that shape the design:

- **Size and identity.**
  - **GOV-SD-04/09:** the domain is **18 machines** (GOV00–GOV17), not the received 315.
  - **GOV-SD-05:** per-machine regions in the band `[16960:17429]`, clear of the corpus (which ends at 16944) and of the clone space (from 20480).
- **Peer domain.**
  - **GOV-SD-10/11, observe vs decide:** threat classification is a **peer domain, threat-dynamics**. It produces the red-team gate, the canary drift score and the cross-domain exposure aggregate; this domain consumes them.
  - **GOV-SD-12:** one shared extension corpus for both domains.
- **Quorum and sources.**
  - **GOV-SD-13:** the human **approval quorum** (q-of-n signers) is distinct from the **engine quorum**.
  - **GOV-SD-16:** inputs are **simulated Sources** through the ISRE until real producers exist, with producers staged by milestone.
- **Baseline.** GOV-SD-15/18 pins the governing paper as V0.18, with **V0.19** provisionally accepted as the current baseline.
- **Automaton rules.**
  - **GOV-SD-19:** outputs are latched.
  - **GOV-SD-22:** SR latches are automaton state inside one closed CES, not a feedback cell.
  - **GOV-SD-23:** a CES may have several initial and final events, as in R = (a+b)c.
- **Documents and grants.**
  - **GOV-SD-29:** the authoritative document contracts are `tools/governance_contracts.py`.
  - **GOV-SD-30/31:** only an agent that produces a POD document holds `pod.write`, and every workflow runs in a frame.
  - **GOV-SD-32:** near-miss triage writes **proven** rule sets only (replay passed and parity holds, before the quorum signs). Provisional sets are never memorialized in the PODs.

### Step 3. Sources and standards (partly done)

The baseline is pinned. **145 simulated-Source definitions** were built on 2026-11-27, using 1,540 Sources, one per input cell, each deterministic in `globalStep`. The per-milestone framework scope (`source-requirements.json`, GOV-R07/R28) and producer staging remain open. Until they exist, **every alignment claim below is design intent, and crosswalk references stay marked unpinned**.

#### The standards and frameworks driving the design

| Area | Standards and frameworks | What they drive |
|---|---|---|
| Certifiable management systems | ISO/IEC 42001 (AIMS, with the Annex A Statement of Applicability); ISO/IEC 42005 (impact assessment); ISO/IEC 42006 (audit and certification bodies); CSA AI Controls Matrix | GOV01 impact-dossier lifecycle, GOV13 control-crosswalk assembler, SoA template, auditor evidence packs |
| National risk and agent standards | NIST AI RMF 1.0 (Govern, Map, Measure, Manage); NIST AI 600-1; NIST AI 100-2 (adversarial ML); NIST AI Agent Standards Initiative (Feb 2026); NIST SP 2400-102 2026 initial public draft, which the owner reviewed against the hardening workplan | Scope decisions GOV-SD-09–16; mapping of timing objectives; the measure functions in W3 |
| Binding regulation | EU AI Act: Art. 12 record-keeping, Art. 14 human oversight, Art. 27 FRIA, Art. 50 transparency, Art. 73 serious-incident reporting; Colorado AI Act; Texas TRAIGA; China AI Safety Governance Framework 3.0 | GOV01/02 FRIA and task sufficiency, GOV10 synthetic-transparency gate, GOV11 human-review gate, GOV12 serious-incident responder |
| Ethics and socio-technical principles | OECD AI Principles; UNESCO Recommendation; IEEE 7000; UN Global Dialogue on AI Governance | GOV03 socio-technical bias audit; quorum-diversity rule |
| Agent and threat landscape | OWASP Top 10 for Agentic Applications (ASI01, 07, 08, 09); OWASP Agent Control Standard; MITRE ATLAS; MCP, ACP, A2A | GOV16 cross-domain delegation cap, GOV10 egress at the A2A/MCP boundary, threats T1–T22 |
| Supply chain and identity | SLSA attestation, SPIFFE identities, AIBOM pinning, CRL/OCSP | GOV05 AIBOM provenance pin, GOV15 attested-source gate, GOV17 quorum-key revocation |
| Records and proofs | RFC 8785 canonical JSON with Ed25519 receipts; Solid-OIDC with DPoP; JSON Schema 2020-12; W3C SHACL | Hash-chained receipts, approver ≠ preparer, the 21 document contracts and release shapes |

### Step 4. Asset catalogue and document contracts (built 2026-11-28)

`tools/build_asset_catalog.py` and `tools/build_contracts.py` generate the catalogue and contracts from definitions; nothing is hand-edited.

- **Catalogue.** **21 governance document types** with 24 dependency edges. The graph is acyclic, and a new upstream revision makes its downstream documents STALE. Each type names its producer, approval, storage, required fields with their basis, and completion Source.
- **Contracts.** **21 JSON Schemas** (2020-12, `schemaVersion` 0.1.0), **21 templates**, and release-v0.0.3 **SHACL shapes** with five SPARQL rules for what JSON Schema cannot express.
- **Baseline verification.** Every received constant was checked against V0.19:
  - `[0:17087]` was wrong (the corpus ends at 16944);
  - a 60-second floor had no source and was dropped;
  - the keyring-diversity rule was corrected.
- **Fixtures.** 21 valid and 12 invalid synthetic instances; 33 of 33 behave as expected under the release shapes.

### Steps 6–7. Families, agents and workflows

- **Seven workflows (W1–W7):**
  - W1 domain admission;
  - W2 rule-epoch promotion;
  - W3 runtime assurance (exposure, latency, delegation);
  - W4 egress transparency;
  - W5 incident and audit;
  - W6 hardening (emergency deployments, quorum keys);
  - W7 recertification.
- **Agents.** 16 runtime-neutral behaviours (`schemas/agent-behavior.schema.json`), each with a completion Source. localOpenClawStack renders them for OpenClaw and ACP.
- **Sources.** 38 input Sources and 16 completion Sources.
- **Families and runbooks** (step 6) remain open.

## 2. Design automation guardrails

Every artefact is **generated**, and each generator has a `--check` mode that fails on drift. Each verifier is proven by **deliberate mutation**: the package records each mutation it injected and showed was caught.

### 2.1 Package and contract guardrails

| Verifier | What it enforces | Mutations shown to be caught |
|---|---|---|
| `verify_package.py` | Received files present and unchanged; corpora consistent | — |
| `verify_assets.py` | Catalogue reproducible; every agent maps to a type; every SHACL class and schema covered; no field dropped; graph acyclic; lifecycle states; unique unversioned `$id`; writers both ways; every workflow framed; proven-set rule | Dropped field, cycle, versioned `$id`, hand-edited catalogue, unmapped agent, revoked grant, stray grant, unframed W3, provisional set in POD, quorum signing a provisional set |
| `verify_contracts.py` | Ajv strict mode; fixtures rejected by their marked layer; pyshacl release shapes; citations present in both baselines | T15 rule dropped, TTL loosened, hand-edited schema, false baseline claim, versioned namespace |

### 2.2 Machine-authoring guardrails

`verify_machines.py` runs the repository's own gates plus the domain's:

- **Schema.** Valid against `schemas/machine.schema.json` (Ajv).
- **CES rules.**
  - **One CES, one pattern** (`check-one-ces-one-pattern.py`, 0 violations).
  - Every CES is **one regular expression**, stored in `sequences[].metadata.regularExpression`.
  - Initial and final events present, next-active lists closed, and every event reachable.
- **Clone contract.** The 11 templates are cloneable and nothing else is; templates reserve lifecycle lanes in cells 2–7 and publish no bus edges.
- **Placement.** No region overlap, clear of the corpus and the clone space; unique filenames; the `GOV` prefix is free.
- **Agents.** Every agent trigger is a real CES, and every completion lane lies inside its machine's input.
- **Determinism.** The build is reproducible, and **every fixture replays** under SURFACE_SPEC's transition rule.
- **Simulated Sources.** The build fails unless the composed vectors drive the machine exactly as its fixture does.

### 2.3 Governance guardrails the machines themselves enforce

- **Agent steps are chains:** requested, then completed or failed. Nothing completes on an agent's word.
- **Approvals require a dwell on a rendered diff.** Approver ≠ preparer, and the quorum must be diverse across organizational units.
- **Watchdogs latch.** They trip on a sustained breach and release only after their agent's triage.
- **Meta-governance runs at zero exposure.** Epoch promotions never execute speculatively.
- **Only proven rule sets are signed.** The `proven-same-bytes` shape fails any proven set whose bytes differ from those the replay proved.

## 3. Develop: machine conversion (Step 5, built 2026-11-21, rebuilt 0.2.0)

`tools/build_machines.py` builds `machines/` from SPECIFICATION §4.3 and the hardening rules, not from the received corpora. The current state:

- **Machines.** 18, binary (`bitsPerElement` 1), with 10-element outputs: halt, revoke, permit, incident, parked, approach, latch, rework, agent-requested, overdue. GOV00 aggregates the domain verdicts.
- **CESs.** 159, after GOV-SA-23 added an idle CES to each machine.
- **Fixtures and simulations.** 154 of each.
- **Specification resolutions.** `semantic-amendments.json` records them (GOV-SA-01–25). The 22 original ones were approved by the owner (GOV-SD-17).
- **Latch declaration.** Since 2026-12-12 every machine declares single-shot or latched output (CI#1028, Machines #516).

### Running example: promoting a rule epoch from a near-miss (GOV04, W2)

GOV04 `rule-epoch-promotion` reads 13 binary cells at input offset 17008 and writes 10 cells at output offset 17262. Its CESs, as built, are these:

```
S0_Init → S1_AgentRunning:
  [req_epoch_swap ∧ lane_in_workflow ∧ lane_step_running ∧ ¬replay_completed]

S1_Replayed → S2_AwaitingQuorum:
  [req_epoch_swap ∧ gate_3of3_parity ∧ replay_completed ∧ replay_pass
   ∧ gate_aibom_pinned ∧ ¬lane_re_pinned ∧ ¬lane_stale ∧ ¬quorum_valid]

S2_AwaitingQuorum → S3_Promoted:
  (that event){2} · [¬lane_re_pinned ∧ ¬lane_stale ∧ quorum_valid]   ← the dwell

S2 → Rejected:  … · [lane_re_pinned]   or   … · [lane_stale]
S1 → Rejected:  parity = 0, or AIBOM not pinned, or replay failed
```

The workflow runs as follows:

1. **Near-miss.** An abandoned K-line in some business domain reaches W2's triage agent.
2. **Candidate.** The triage agent proposes a **CANDIDATE-RULE-SET** as a frame return.
3. **Replay and parity.** Replay and engine parity run on it from the frame. `replay_completed` and `replay_pass` arrive as completion Sources; `gate_3of3_parity` and `gate_aibom_pinned` arrive from their producers.
4. **Proven set.** Only once replay passes and parity holds does triage write a **PROVEN-RULE-SET** to the POD (GOV-SD-32).
5. **Quorum.** GOV04 waits in `S2_AwaitingQuorum`, a parked one-shot continuation that costs no engine clone. QUORUM-LEDGER's `candidateBundleUri` points at the proven set.
6. **Promotion or rejection.** `S3_Promoted` requires the dwell (the awaiting event held for two steps) and then a valid quorum. Rejection is immediate if the proposal goes stale or is re-pinned mid-wait, if parity fails, or if the AIBOM is unpinned.
7. **Emergency path.** If signers are unreachable during an emergency, **GOV15 break-glass** takes over. It requires attested sources and distinct principals, opens an emergency epoch, and either **ratifies** (quorum plus parity) or **expires and revokes**. Fail-closed never becomes fail-forever.

## 4. Testing

| Level | What runs | Status |
|---|---|---|
| Authoring replay | 154 fixtures under SURFACE_SPEC's transition rule (latched evaluator) | Pass |
| Contract fixtures | 33 under schemas and shapes | 33 of 33 |
| Simulated Sources | 154 simulations composed from deterministic waveforms | Built; the build fails on any mismatch |
| **Live engine run** (`tools/live_probe.py`), 2026-11-27 | 18 machines registered at run time on the extension-corpus universe (plaintext lane) | **154 of 154 agree 3-of-3 (C++, LSP, Scala)** and match the latched expectation. Rust and Go agree on all 154. Zero-writes confirmed (GOV-SA-20/23); band-edge values stay in band (GOV-R32) |
| Acceptance (step 8): positive, negative, boundary cases | `acceptance/` | **Open** |
| Agent runtime | Renders for OpenClaw and ACP | Rendered; live A2A dispatch with frame capability not built (GOV-R21, R27) |

The live run was plaintext: it tested machine semantics, not transport.

## 5. Verification: admission (Step 9, open)

The domain will go through the same `approve-domain.sh` path as energy-infrastructure:

1. **`plan`** inventories hashes and every known CES scope.
2. **`prepare`** runs the following:
   - fresh exact-scope runtimes and full ISRE/OSRE trajectories;
   - CES recording at **5-of-5** (CI#839, 2026-12-09);
   - strict corpus checks and ELK/HermiT reasoning;
   - a mandatory, reviewed **`DOMAIN_INTEGRATION_RUNNER`**.

   For this domain the runner must exercise real source→PE→RE→consumer behaviour: Solid POD writes, completion Sources, A2A egress and frames. Simulated Sources do not pass this gate.
3. **`reconcile-counts`** checks that the baseline plus 18 machines equals the result.
4. **`submit`** produces draft PRs and a NOT APPROVED evidence prerelease.
5. **Independent GitHub review** of the exact heads.
6. **`finalize`** creates the signed `domain/ai-governance-regime/v<n>` tag.

**Prerequisites still open:**

- **GOV-R11:** the shared extension corpus in RealityEngine_CI.
- **GOV-R19:** frame facts and step-agent completion in localAssetStorageStack.
- **GOV-R20:** real producers in each repository.
- **GOV-R21/R27:** Manager A2A AgentDriver, with task-scoped capabilities only.
- **GOV-R23:** the threat-dynamics package and its published-lane contract.
- **GOV-R25:** confirm s_safe in the arbiter.
- **GOV-R26:** engine-side hash chain for GOV13.
- **GOV-R28:** pinned framework requirements.
- **GOV-R04:** allocation through the admission workflow.

## 6. Certification: what this domain can and cannot claim

- **Evidence, not certification.** The domain produces the **evidence** a certifier needs: GOV13's control crosswalk and the sealed auditor evidence pack (`{podBase}/audit/audit-pack-{epochId}.jsonld`, GOV-SD-26), the Statement of Applicability, impact dossiers, FRIAs and bias audits. **ISO/IEC 42001 certification itself is granted by an accredited certification body operating under ISO/IEC 42006**, not by the engine. The EU AI Act conformity route and the Art. 73 notice are likewise external acts the domain prepares and records.
- **Corpus admission.** Admission certifies only that the machines behave as reviewed, by native parity and the integration gate, plus independent review.
- **Approval quorum.** The human approval quorum (GOV-SD-13) is a governance certification inside each epoch. It is separate from both of the above.
- **Recertification (W7).** GOV14's periodic timer keeps certification from becoming a one-time event: every admitted domain, this one included, is recertified annually.

## 7. Deploy (Step 10, open)

After admission:

1. `package-deployment` freezes `deployments/<v>/machines/` with exact hashes.
2. `deploy` copies **only runtime JSON** into `machines/domains/ai-governance-regime/`; templates, contracts, agents and evidence stay in the factory.
3. `check-deployment` verifies the copy, and `publish-deployment` signs it.

Two things make this deployment unlike a business domain's:

- **It is self-governing.** Once live, W2/GOV04 governs subsequent rule epochs **of this domain too**, and GOV15/GOV17 provide the emergency and key-revocation paths that keep a governance bug from bricking deployment.
- **It must be admitted with threat-dynamics.** The two domains share an extension corpus, and threat-dynamics produces three of this domain's inputs. Its published-lane contract has to exist first.

## 8. Where the domain stands (2026-12-13)

- **Done:**
  - Step 1 (intake), Step 2 (scope), Step 4 (catalogue and contracts), Step 5 (machines), Step 7 (agents and workflows);
  - simulated Sources;
  - the 154/154 live 3-of-3 run, with Rust and Go agreeing;
  - latches as automaton state, multiple initial events, and the latch declaration (12-12).
- **Open:**
  - Step 3 framework requirements, Step 6 families and runbooks, Step 8 acceptance, Step 9 admission, Step 10 deployment;
  - the prerequisites listed in section 5.
- **Watch items:**
  - Contract schemas and machine labels still say **"three voters plus followers" (CI#842)** and `gate_3of3_parity`. The engine quorum has been 5-of-5 since 2026-12-09 (CI#839). These need a contract revision before admission.
  - SPECIFICATION.md still uses the `…/v0.18#` namespace.

*Foundations: Minsky, Winston, and Hewitt, de Jong and Barber.*
