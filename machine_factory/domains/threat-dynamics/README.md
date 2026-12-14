# threat-dynamics (factory package)

Threat classification and dynamic, reactive threat observability for agentic
systems, after NIST SP 2400-102e2026 ipd §4 (NISTAML.061–.067). A peer of
`ai-governance-regime`: this domain observes, governance decides.

- [SPECIFICATION.md](SPECIFICATION.md): machines, outputs, published lanes,
  simulated Sources.
- [PACKAGE_STATUS.md](PACKAGE_STATUS.md): the factory steps and what each
  produced.
- [REVIEW_QUEUE.md](REVIEW_QUEUE.md): open findings.
- `scope-decisions.json`, `semantic-amendments.json`,
  `admission-source-manifest.json`.
- `source-requirements.json`, `source-reference-map.json`: Step 3 framework
  pinning and M1/M2 signal staging (builder output).
- `families/*.json`, `runbooks/*.md`, `runbook-resolution.json`: Step 6
  observe-only accountable families and runbooks (builder output).
- `acceptance/acceptance-cases.json`: Step 8 deterministic synthetic acceptance
  cases (builder output), alongside `acceptance/live-run-2026-11-26.json`.
- `threat-sources.json`: a builder output. Change `tools/build_machines.py`.

```bash
python3 tools/build_machines.py          # write machines/ and threat-sources.json
python3 tools/build_requirements.py      # write source-requirements.json and source-reference-map.json
python3 tools/build_families.py          # write families/, runbooks/ and runbook-resolution.json
python3 tools/build_acceptance.py        # write acceptance/acceptance-cases.json
python3 tools/verify_machines.py
python3 tools/verify_requirements.py --self-test-mutations
python3 tools/verify_families.py --self-test-mutations
python3 tools/verify_acceptance.py --self-test-mutations
python3 tools/verify_package.py
```
