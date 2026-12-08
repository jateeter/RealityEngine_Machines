# BACnet working surrogate for FSGIM — 8 December 2026

The owner directed: “focus on the update of 1003 and move forward as far as possible w/o the formal FSGIM spec. BACnet provides FSGIM coverage and we will use BACnet as surogage.” This supplements the earlier FSGIM umbrella policy. **Access to the formal FSGIM text does not block current implementation or bounded qualification.** Existing hash-pinned policies and reviewer receipts remain historical records; this supplement does not silently rewrite them or close a condition.

Use BACnet device/object/property semantics as the working representation for simulated behind-the-meter energy assets. Preserve FSGIM's energy-function context, OPC UA DI identity facets and explicit BEDES/BuildingSync attribute mappings. The independently owned [BACnet surrogate policy](https://github.com/jateeter/localBACnetSstack/blob/272437d8de7fc4a638b3b76ee7fbd0c0e86fb12d/integration/realityengine/fsgim-surrogate-policy.json) binds actual stack-header numeric identifiers and ten families covering the current sixteen simulator asset kinds. It distinguishes native observation subsets, partial models and pending workflows. This inventory is an implementation contract, not proof that all FSGIM requirements are implemented.

The integration direction is BACnet Sources → RealityEngine → governed agentic dispatch → BACnet readback. MCP/A2A specialists supply integrations; independent authorization remains outside the model. All required hardware is simulated, and generic asset templates remain permitted. Templates need actual model behavior, units, quality/freshness, source provenance, operation limits, authorization, readback and failure evidence before a supported capability can be claimed.

[CI PR #1003](https://github.com/jateeter/RealityEngine_CI/pull/1003) owns managed provider integration and its [remaining-work plan](https://github.com/jateeter/RealityEngine_CI/blob/feat/bacnet-provisioned-runtime/docs/BACNET_REMAINING_WORK.md). [Fork PR #4](https://github.com/jateeter/localBACnetSstack/pull/4) owns model persistence, signed owner reconciliation and the surrogate inventory. Progress there supports R06/R07 evidence but does not automatically satisfy AC01's complete-path or ten-window recovery requirements.

## Work that can proceed now

1. Qualify the current native device/point subset, recovery boundaries and explicit owned lifecycle, publishing source-pinned summaries and preserving failures.
2. Extend each surrogate asset family with actual coupled models, independent numerical/state oracles, BACnet object/property semantics and refusal/readback tests. Track unsupported functions explicitly rather than filling the catalog with generic scalar claims.
3. Complete cold-started universe and actual PE-to-RE behavior, current-source engine and required follower evidence, broader recovery/corruption/partial-start faults, and supported operating modes.
4. Qualify authenticated specialists, role separation and independent authority against the selected runtime; complete applicable protocol and mapping evidence.
5. Obtain accountable complete-case acceptance, independent capability certification and corpus admission as separate gates.

Formal FSGIM conformance/equivalence, comprehensive BACnet conformance, physical equipment performance, electricity carbon-intensity attribution and domain admission remain unclaimed. Formal text can refine mappings later; it is not a prerequisite for the work above. The twelve OPEN execution/dependency requirements in [STATUS.md](../../STATUS.md) remain OPEN until their own evidence and decisions are recorded.
