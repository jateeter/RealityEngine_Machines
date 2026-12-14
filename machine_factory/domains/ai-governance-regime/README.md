# AI governance regime (organizational wrapper)

Canonical domain: `ai-governance-regime` · Package `0.2.0` · **CANDIDATES_BUILT_NOT_ADMITTED**

This domain is the organizational wrapper around the RealityEngine. It turns the
obligations of the global AI-governance standards and frameworks into machines
and documents: ISO/IEC 42001, 42005 and 42006, NIST AI RMF and AI 600-1, the EU
AI Act, OWASP's Agentic Top 10, MITRE ATLAS, and the others listed in
[SPECIFICATION.md](SPECIFICATION.md) §2. Examples are impact assessments, AI
bills of materials, quorum-approved rule epochs, runtime watchdogs, egress
transparency, and auditor evidence packs.

It is also the **proof of workflow for new domain production** (see
[scope-decisions.json](scope-decisions.json)). Each factory step is carried out
here and recorded in [PACKAGE_STATUS.md](PACKAGE_STATUS.md), so the next domain
can follow it. The layout follows `../ifrs-accounting/`.

Start with [PACKAGE_STATUS.md](PACKAGE_STATUS.md), then
[REVIEW_QUEUE.md](REVIEW_QUEUE.md), which lists the intake findings that must be
settled before conversion.

## Contents

| Path | What it is |
|---|---|
| [SPECIFICATION.md](SPECIFICATION.md) | Architecture, gap analysis against the global frameworks, the threat model, base templates `M-GOV-01`–`14`, Solid JSON-LD schemas, and the baseline roadmap |
| [GAP_ANALYSIS.md](GAP_ANALYSIS.md) | The wrapper's threat and gap analysis: seven residual gaps |
| [HARDENING_TRANSITION_RULES.md](HARDENING_TRANSITION_RULES.md) | Input cells `16987`–`16991` and the transition rules for `M-GOV-15`–`17` |
| [RESOLUTION_WORKPLAN.md](RESOLUTION_WORKPLAN.md) | The 8-week, 4-phase workplan closing the seven gaps |
| [REVIEW_QUEUE.md](REVIEW_QUEUE.md) | Review findings and their dispositions |
| [CONNECTED_WORKFLOW.md](CONNECTED_WORKFLOW.md) | Interconnectivity needs (lanes, buses, Sources, temporal order) and the seven agentic workflows the wrapper requires |
| `machines/` | 18 candidate machines (GOV00–GOV17): schema-conformant, lifecycle lanes on templates, chained CESs (one regular expression each), agent bindings with completion Sources, fixtures |
| `agent-candidates/ai-governance-regime/` | 16 runtime-neutral agent behaviors (`schemas/agent-behavior.schema.json`); localOpenClawStack renders them for OpenClaw and ACP |
| [agentic-workflow-contract.json](agentic-workflow-contract.json) | Workflows W1–W7: frames, steps, agents, human steps, what each governs |
| [governance-sources.json](governance-sources.json) | All 38 input Sources and 16 completion Sources, with status and consumers |
| [semantic-amendments.json](semantic-amendments.json) | Where the machines resolve or refine the specification (GOV-SA-01–22) |
| [PACKAGE_STATUS.md](PACKAGE_STATUS.md) | Lifecycle, the production steps done and still to do |
| `schemas/governance-asset-shapes.shacl.ttl` + [`.md`](schemas/governance-asset-shapes.md) | SHACL shapes for the governance Solid-pod asset types, and their documentation |
| `schemas/<slug>.schema.json` + `governance-common.schema.json` | The 20 document contracts, JSON Schema 2020-12, `schemaVersion` 0.1.0 |
| `templates/<slug>.md` | Version 0.1 authoring templates, one per document type |
| [`releases/v0.0.3/`](releases/v0.0.3/governance-asset-shapes.ttl) | The SHACL shapes instantiated for release-v0.0.3, and their V0.18 → V0.19 verification record |
| [document-asset-catalog.json](document-asset-catalog.json) + [document-dependencies.json](document-dependencies.json) | The 21 governance document types (producer, approval, storage, required fields and their basis, planned schema) and their 24 dependencies (step 4) |
| [templates/ISO42001-STATEMENT-OF-APPLICABILITY.md](templates/ISO42001-STATEMENT-OF-APPLICABILITY.md) | ISO/IEC 42001 Annex A Statement of Applicability template |
| `amendments/region-allocation.patch.json` + [`.md`](amendments/region-allocation.md) | Proposed ISRE band `[16960:17087]`; does not apply as written (GOV-R04) |
| `intake/` | Received inputs kept as received: both corpora (312 and 315 machines), both original READMEs, and the SoA release note |
| [admission-source-manifest.json](admission-source-manifest.json) | Every received file: its original name, its path here, its role and its sha256 |
| [machine-import-manifest.json](machine-import-manifest.json) | Conversion state: the 18 candidates, CES and fixture counts, families, the proposed band |
| [scope-decisions.json](scope-decisions.json) | Owner decisions that define the package's scope |
| `tools/build_machines.py` | Builds `machines/` from the specification (`--check` for drift) |
| `tools/verify_machines.py` | Runs the repository's schema, pattern and cloneable gates on `machines/`, plus shape, region, name, build and replay checks |
| `tools/verify_package.py` | Integrity of the received files |
| `tools/build_asset_catalog.py` | Builds the asset catalog and its dependencies from the type definitions (`--check` for drift) |
| `tools/verify_assets.py` | Checks the catalog against the agents, Sources, SHACL shapes, draft schemas and the lifecycle's states |
| `tools/governance_contracts.py` | The authoritative document contracts (0.1.0, GOV-SD-29) |
| `tools/build_contracts.py` | Generates the schemas, the release shapes, the templates and the contract fixtures (`--check` for drift) |
| `tools/verify_contracts.py` | Schemas under Ajv strict mode, fixtures per layer, release shapes via pyshacl (`RE_SHACL_PYTHON`), V0.19 baseline checks |
| [source-requirements.json](source-requirements.json) + [source-reference-map.json](source-reference-map.json) | Step 3 pinned framework editions (7 in-scope / 6 out-of-scope), 24 controls (GOV-R28), milestone Source producer staging, and 18-machine reference map (`tools/build_requirements.py`, `tools/verify_requirements.py`) |
| `families/` + `runbooks/` + [runbook-resolution.json](runbook-resolution.json) | Step 6 accountable families and operational runbooks for W1–W7 covering all 18 machines, 16 agents and 21 asset types (`tools/build_families.py`, `tools/verify_families.py`) |
| `acceptance/acceptance-cases.json` | Step 8 deterministic synthetic acceptance suite covering all 18 machines, W1–W7, 5-of-5 parity, DWELL=2, DEBOUNCE=3, T15/T16, Art. 50/73 and published lanes (`tools/build_acceptance.py`, `tools/verify_acceptance.py`) |

The received files were renamed and moved, not edited. The documents still
refer to each other by their received names; `admission-source-manifest.json`
maps each received name to its path here.

## Verify

```bash
python3 tools/verify_machines.py   # the candidate machines
python3 tools/verify_package.py    # the received files
python3 tools/verify_assets.py     # the asset catalog
python3 tools/verify_contracts.py  # the schemas, templates and release shapes (RE_SHACL_PYTHON for the shapes run)
python3 tools/verify_requirements.py --self-test-mutations  # Step 3 framework requirements, crosswalk and staging
python3 tools/verify_families.py --self-test-mutations      # Step 6 accountable families and operational runbooks
python3 tools/verify_acceptance.py --self-test-mutations    # Step 8 synthetic acceptance suite (18 machines, W1-W7)
```

`verify_machines.py` runs the repository's own schema (Ajv), one-CES-one-pattern
and cloneable gates on `machines/`. It also checks event shape, regions, names,
that the build reproduces, and that every fixture replays. `verify_package.py`
checks that every received file is present and unchanged, and that the intake
corpora are consistent. Neither starts engines: fixture outputs come from an
authoring evaluator of SURFACE_SPEC's transition rule and still have to be
confirmed 5-of-5 (QUORUM_CONTRACT.md v2.0, CI#839). Neither judges governance semantics.

## Authority and limitations

Nothing here is admitted corpus. The candidates are in this package's `machines/`, outside runtime discovery, and none is under the repository's `machines/domains/`. No
runtime JSON, region allocation, arbitration, or engine behavior is changed.
The received documents describe mechanisms, such as SPIFFE/TPM attestation,
offline root tokens, CRL polling sources, behavioral canaries, and C2PA egress
tagging. These are designs, not implemented infrastructure (GOV-R09). Passing
`verify_package.py` says the package is intact. It does not say the governance
is correct or that any framework is satisfied.
