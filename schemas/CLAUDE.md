# RealityEngine_Machines Schema Guidance

This directory contains JSON schemas for machine and contract validation.

- Schema changes are cross-repo contract changes.
- Update tests, docs, and affected engine loaders together.
- Use JSON schema-aware editing.
- Verify with contract and validation commands before considering a schema change complete.
- The K-line records (RealityEngine_CI#603): `re-kline.schema.json` (RE half),
  `re-kline-event.schema.json` (`sustain-end`) and `re-isre-composition.schema.json`
  (PE half), sharing `kline-defs.schema.json`. `examples/klines/valid/` must pass
  and each file in `examples/klines/invalid/` (one defect each) must be refused;
  `scripts/validate-schemas.mjs` checks both. The bundle formats are not here yet.
- The don't-care symbol (RealityEngine_CI SURFACE_SPEC.md, "A machine's
  alphabets"): `machine.schema.json` accepts the element `{"value": -1}` only
  without `threshold` and `comparatorType`, and refuses `-1` in an output
  vector. `examples/machines/valid/` must pass and each file in
  `examples/machines/invalid/` (one defect each) must be refused;
  `scripts/validate-schemas.mjs` checks both. They sit outside `machines/`, so no
  engine loads them.
- AAuth agent bindings (`AAUTH-09`, RealityEngine_Machines#597):
  `agent-binding.schema.json` accepts optional `aauthAgent`
  (`aauth:<local>@<domain>`, optional `+<discriminator>` for depth-1 clones per
  AAuth draft 00 §5.2 / §11.1.1) and optional `agentDirectoryEntry` (explicit
  key in `RE_A2A_DIRECTORY_PATH` for Agent Provider resolution via
  `scripts/resolve_agent_provider.py`). `examples/agent-binding/valid/` must
  pass and `examples/agent-binding/invalid/` (one defect each) must be refused;
  `scripts/validate-schemas.mjs` checks both.

## Standing rules

The standing rules are in
`../../RealityEngine_CI/docs/ENGINEERING_CONTRACT.md`, which is
authoritative. They are not listed or summarised here, so this file never
falls behind the contract. Read it before changing anything here.
