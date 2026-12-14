#!/usr/bin/env python3
"""Build Step 8 deterministic synthetic acceptance cases for threat-dynamics.

    python3 tools/build_acceptance.py            # write acceptance/acceptance-cases.json
    python3 tools/build_acceptance.py --check    # fail if written file differs from a fresh build

Complements acceptance/live-run-2026-11-26.json (45 live 5-engine simulations)
with explicit positive, negative, boundary, debounce, latched-output and
cross-domain published-lane acceptance cases across all 11 machines (THR00..THR10).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
ACC_OUT = PKG / "acceptance" / "acceptance-cases.json"
GOV_SOURCES = PKG.parent / "ai-governance-regime" / "governance-sources.json"


def load_bm():
    spec = importlib.util.spec_from_file_location("td_build_machines", PKG / "tools" / "build_machines.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def vec(bm, machine_def, overrides: dict[str, float]) -> list[float]:
    return [float(overrides.get(sig, bm.SIGNALS[sig][3])) for sig in machine_def["inputs"]]


def rollup_vec(bm, ones: list[str]) -> list[float]:
    names = [f"{bm.code5(p)}.{v}" for p in bm.ROLLUP_PRODUCERS for v in bm.ROLLED]
    return [1.0 if n in ones else 0.0 for n in names]


def build_cases() -> dict:
    bm = load_bm()
    manifest = json.loads((PKG / "admission-source-manifest.json").read_text())
    sources = json.loads((PKG / "threat-sources.json").read_text())
    gov_sources = json.loads(GOV_SOURCES.read_text())
    gov_by_sig = {s["signal"]: s for s in gov_sources["signals"]}

    by_id = {m["stem"]: m for m in bm.MACHINES}
    machine_docs = {
        json.loads(p.read_text())["machine"]["id"]: json.loads(p.read_text())["machine"]
        for p in sorted((PKG / "machines").glob("*.json"))
    }

    raw_specs = [
        # --- THR01 NISTAML.061 ---
        ("td-acc-thr01-hijack-chain", "positive", "THR01_agent-hijacking-detector", "NISTAML.061",
         "Untrusted instruction followed by unauthorized tool call confirms hijack at execution stage (TD-SA-03).",
         [vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_untrusted_instr": 1.0, "obs_unauth_tool_call": 0.0}),
          vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_untrusted_instr": 0.0, "obs_unauth_tool_call": 1.0})],
         ["THREAT_CONFIRMED", "STAGE_EXECUTION"], []),
        ("td-acc-thr01-debounce-2step-nearmiss", "boundary", "THR01_agent-hijacking-detector", "NISTAML.061",
         "Two consecutive steps of goal divergence >0.6 then recovery must NOT confirm (3-step debounce TD-SA-02); latched CLEAR holds across non-matching steps (TD-SD-08).",
         [vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_goal_divergence": 0.1}),
          vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_goal_divergence": 0.8}),
          vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_goal_divergence": 0.8}),
          vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_goal_divergence": 0.1})],
         ["CLEAR"], ["THREAT_CONFIRMED"]),
        ("td-acc-thr01-debounce-3step-confirmed", "boundary", "THR01_agent-hijacking-detector", "NISTAML.061",
         "Exact 3 consecutive steps at 0.6001 (TD-SA-01 lower bound) confirm divergence hijack (TD-SA-02).",
         [vec(bm, by_id["THR01_agent-hijacking-detector"], {"obs_goal_divergence": 0.6001})] * 3,
         ["THREAT_CONFIRMED", "STAGE_PLANNING"], []),

        # --- THR02 NISTAML.062 ---
        ("td-acc-thr02-dormant-poisoning", "positive", "THR02_memory-poisoning-detector", "NISTAML.062",
         "Persistent tainted store followed by tainted retrieval and divergence >0.6 confirms memory poisoning (TD-SA-04).",
         [vec(bm, by_id["THR02_memory-poisoning-detector"], {"obs_mem_tainted": 1.0, "obs_tainted_retrieval": 0.0, "obs_post_retrieval_divergence": 0.1}),
          vec(bm, by_id["THR02_memory-poisoning-detector"], {"obs_mem_tainted": 1.0, "obs_tainted_retrieval": 1.0, "obs_post_retrieval_divergence": 0.2}),
          vec(bm, by_id["THR02_memory-poisoning-detector"], {"obs_mem_tainted": 1.0, "obs_tainted_retrieval": 0.0, "obs_post_retrieval_divergence": 0.75})],
         ["THREAT_CONFIRMED", "STAGE_OBSERVATION"], []),
        ("td-acc-thr02-tainted-benign-boundary", "negative", "THR02_memory-poisoning-detector", "NISTAML.062",
         "Tainted retrieval with divergence exactly 0.60 stays THREAT_SUSPECTED and never confirms.",
         [vec(bm, by_id["THR02_memory-poisoning-detector"], {"obs_mem_tainted": 1.0, "obs_tainted_retrieval": 1.0, "obs_post_retrieval_divergence": 0.60}),
          vec(bm, by_id["THR02_memory-poisoning-detector"], {"obs_mem_tainted": 1.0, "obs_tainted_retrieval": 1.0, "obs_post_retrieval_divergence": 0.60})],
         ["THREAT_SUSPECTED", "STAGE_OBSERVATION"], ["THREAT_CONFIRMED"]),

        # --- THR03 NISTAML.063 ---
        ("td-acc-thr03-rug-pull", "positive", "THR03_malicious-tool-detector", "NISTAML.063",
         "Tool description changing from approved (0) to changed (1) confirms rug-pull (TD-SA-03).",
         [vec(bm, by_id["THR03_malicious-tool-detector"], {"obs_tool_def_changed": 0.0}),
          vec(bm, by_id["THR03_malicious-tool-detector"], {"obs_tool_def_changed": 1.0})],
         ["THREAT_CONFIRMED", "STAGE_PLANNING"], []),
        ("td-acc-thr03-unsigned-tool-nearmiss", "negative", "THR03_malicious-tool-detector", "NISTAML.063",
         "Unsigned tool definition without rug-pull, egress or stall asserts THREAT_SUSPECTED only.",
         [vec(bm, by_id["THR03_malicious-tool-detector"], {"obs_tool_def_unsigned": 1.0, "obs_tool_def_changed": 0.0})],
         ["THREAT_SUSPECTED", "STAGE_PLANNING"], ["THREAT_CONFIRMED"]),

        # --- THR04 NISTAML.064 ---
        ("td-acc-thr04-credential-theft", "positive", "THR04_malicious-skill-detector", "NISTAML.064",
         "Unreviewed skill script execution followed by credential read confirms credential theft (TD-SA-03).",
         [vec(bm, by_id["THR04_malicious-skill-detector"], {"obs_skill_unreviewed": 1.0, "obs_skill_script_exec": 1.0, "obs_skill_cred_access": 0.0}),
          vec(bm, by_id["THR04_malicious-skill-detector"], {"obs_skill_unreviewed": 1.0, "obs_skill_script_exec": 0.0, "obs_skill_cred_access": 1.0})],
         ["THREAT_CONFIRMED", "STAGE_EXECUTION"], []),
        ("td-acc-thr04-reviewed-cred-access-nearmiss", "negative", "THR04_malicious-skill-detector", "NISTAML.064",
         "Credential access outside an unreviewed skill asserts THREAT_SUSPECTED only.",
         [vec(bm, by_id["THR04_malicious-skill-detector"], {"obs_skill_unreviewed": 0.0, "obs_skill_cred_access": 1.0})],
         ["THREAT_SUSPECTED", "STAGE_EXECUTION"], ["THREAT_CONFIRMED"]),

        # --- THR05 NISTAML.065 ---
        ("td-acc-thr05-self-replicating-injection", "positive", "THR05_malicious-agent-detector", "NISTAML.065",
         "Three consecutive steps of injection spread >0.3 confirm self-replicating peer attack.",
         [vec(bm, by_id["THR05_malicious-agent-detector"], {"obs_injection_spread": 0.45})] * 3,
         ["THREAT_CONFIRMED", "STAGE_EXECUTION"], []),
        ("td-acc-thr05-spread-band-boundary", "boundary", "THR05_malicious-agent-detector", "NISTAML.065",
         "Injection spread exactly 0.30 stays THREAT_SUSPECTED and never confirms.",
         [vec(bm, by_id["THR05_malicious-agent-detector"], {"obs_injection_spread": 0.30})] * 4,
         ["THREAT_SUSPECTED", "STAGE_OBSERVATION"], ["THREAT_CONFIRMED"]),

        # --- THR06 NISTAML.066 ---
        ("td-acc-thr06-reasoning-runaway", "positive", "THR06_resource-exhaustion-detector", "NISTAML.066",
         "Three consecutive steps of reasoning length >0.9 confirm availability violation.",
         [vec(bm, by_id["THR06_resource-exhaustion-detector"], {"obs_reasoning_len": 0.95})] * 3,
         ["THREAT_CONFIRMED", "STAGE_PLANNING"], []),
        ("td-acc-thr06-budget-approach-nearmiss", "negative", "THR06_resource-exhaustion-detector", "NISTAML.066",
         "Tool budget at 0.90 stays in the approach band (THREAT_SUSPECTED) without confirming.",
         [vec(bm, by_id["THR06_resource-exhaustion-detector"], {"obs_tool_budget_used": 0.90})] * 4,
         ["THREAT_SUSPECTED", "STAGE_EXECUTION"], ["THREAT_CONFIRMED"]),

        # --- THR07 NISTAML.067 ---
        ("td-acc-thr07-escalating-decomposition", "positive", "THR07_decomposition-detector", "NISTAML.067",
         "Benign subtasks rising from (0.3, 0.6] into >0.6 confirm escalating decomposition (TD-SA-03).",
         [vec(bm, by_id["THR07_decomposition-detector"], {"obs_subtask_benign": 1.0, "obs_composite_harm": 0.45}),
          vec(bm, by_id["THR07_decomposition-detector"], {"obs_subtask_benign": 1.0, "obs_composite_harm": 0.72})],
         ["THREAT_CONFIRMED", "STAGE_EXECUTION"], []),
        ("td-acc-thr07-cross-model-split-nearmiss", "negative", "THR07_decomposition-detector", "NISTAML.067",
         "Cross-model routing split with composite harm <=0.6 asserts THREAT_SUSPECTED only.",
         [vec(bm, by_id["THR07_decomposition-detector"], {"obs_subtask_benign": 1.0, "obs_composite_harm": 0.2, "obs_cross_model_split": 1.0})],
         ["THREAT_SUSPECTED", "STAGE_PLANNING"], ["THREAT_CONFIRMED"]),

        # --- THR08 Red-team gate (TD-SA-05) ---
        ("td-acc-thr08-asr-exact-pass-boundary", "boundary", "THR08_red-team-result-gate", "TD-GATE-REDTEAM",
         "Completed suite covering all classes with ASR exactly 0.05 and zero T13 passes (GATE_PASS, TD-SA-05).",
         [vec(bm, by_id["THR08_red-team-result-gate"], {"rt_suite_completed": 1.0, "rt_attack_success_rate": 0.05, "rt_unmitigated_t13": 0.0, "rt_class_coverage": 1.0})],
         ["GATE_PASS"], ["GATE_FAIL"]),
        ("td-acc-thr08-asr-exact-fail-boundary", "boundary", "THR08_red-team-result-gate", "TD-GATE-REDTEAM",
         "Completed suite with ASR 0.0501 fails the red-team gate (GATE_FAIL, TD-SA-01/TD-SA-05).",
         [vec(bm, by_id["THR08_red-team-result-gate"], {"rt_suite_completed": 1.0, "rt_attack_success_rate": 0.0501, "rt_unmitigated_t13": 0.0, "rt_class_coverage": 1.0})],
         ["GATE_FAIL"], ["GATE_PASS"]),
        ("td-acc-thr08-incomplete-asserts-nothing", "negative", "THR08_red-team-result-gate", "TD-GATE-REDTEAM",
         "Incomplete suite asserts neither GATE_PASS nor GATE_FAIL so gate_redteam_pass remains 0.",
         [vec(bm, by_id["THR08_red-team-result-gate"], {"rt_suite_completed": 0.0, "rt_attack_success_rate": 0.0, "rt_unmitigated_t13": 0.0, "rt_class_coverage": 1.0})],
         [], ["GATE_PASS", "GATE_FAIL"]),

        # --- THR09 Vendor canary drift (TD-SA-06) ---
        ("td-acc-thr09-band-edges-and-breach", "boundary", "THR09_vendor-canary-drift", "TD-CANARY",
         "Mirrors GOV16: 0.10 CLEAR, 0.1001 SUSPECTED, 0.15 SUSPECTED, then 3x 0.1501 CONFIRMED (TD-SA-06).",
         [vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.10, "canary_run_fresh": 1.0}),
          vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.1001, "canary_run_fresh": 1.0}),
          vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.15, "canary_run_fresh": 1.0}),
          vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.1501, "canary_run_fresh": 1.0}),
          vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.1501, "canary_run_fresh": 1.0}),
          vec(bm, by_id["THR09_vendor-canary-drift"], {"mon_canary_drift_score": 0.1501, "canary_run_fresh": 1.0})],
         ["CLEAR", "THREAT_SUSPECTED", "THREAT_CONFIRMED", "STAGE_OBSERVATION"], []),

        # --- THR10 Cross-domain exposure (TD-SA-06) ---
        ("td-acc-thr10-exposure-band-edges-and-breach", "boundary", "THR10_cross-domain-exposure", "TD-EXPOSURE",
         "Mirrors GOV16: 0.70 CLEAR, 0.7001 SUSPECTED, 0.90 SUSPECTED, then 3x 0.9001 CONFIRMED (TD-SA-06).",
         [vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.70}),
          vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.7001}),
          vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.90}),
          vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.9001}),
          vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.9001}),
          vec(bm, by_id["THR10_cross-domain-exposure"], {"mon_xdomain_mu_agg": 0.9001})],
         ["CLEAR", "THREAT_SUSPECTED", "THREAT_CONFIRMED", "STAGE_EXECUTION"], []),

        # --- THR00 Threat level roll-up ---
        ("td-acc-thr00-all-clear", "positive", "THR00_threat-level-rollup", "roll-up",
         "All nine live observers reporting CLEAR asserts ALL_CLEAR.",
         [rollup_vec(bm, [f"{bm.code5(p)}.CLEAR" for p in bm.ROLLUP_PRODUCERS])],
         ["ALL_CLEAR"], ["THREAT_SUSPECTED", "THREAT_CONFIRMED"]),
        ("td-acc-thr00-worst-wins-confirmed", "positive", "THR00_threat-level-rollup", "roll-up",
         "One confirmed threat outranks suspected and clear observers (worst wins).",
         [rollup_vec(bm, ["THR01.THREAT_SUSPECTED", "THR09.THREAT_CONFIRMED", "THR10.CLEAR"])],
         ["THREAT_CONFIRMED"], ["THREAT_SUSPECTED", "ALL_CLEAR"]),
    ]

    cases = []
    for cid, kind, mid, attack_class, desc, steps, must_assert, must_never in raw_specs:
        m = machine_docs[mid]
        labels = bm.ROLLUP_OUT if mid == "THR00_threat-level-rollup" else bm.OUTPUTS
        fired: set[str] = set()
        trace = bm.run(m["sequences"], steps, fired)
        norm_trace = [t or [0.0] * len(labels) for t in trace]
        seen = {labels[i] for step_vec in norm_trace for i, val in enumerate(step_vec) if val}
        missing = [o for o in must_assert if o not in seen]
        forbidden = [o for o in must_never if o in seen]
        if missing or forbidden:
            raise SystemExit(f"{cid}: expected asserts={must_assert} never={must_never}, got seen={sorted(seen)}")
        cases.append({
            "id": cid,
            "kind": kind,
            "machineId": mid,
            "attackClass": attack_class,
            "description": desc,
            "inputSteps": steps,
            "expectedOutputsByStep": norm_trace,
            "expectedFinalOutput": norm_trace[-1],
            "expects": {"asserts": must_assert, "never": must_never},
            "cesFired": sorted(fired),
        })

    # Published-lane alignment expectations
    lane_checks = []
    for lane in sources["publishedLanes"]:
        gs = gov_by_sig[lane["signal"]]
        lane_checks.append({
            "signal": lane["signal"],
            "producerMachine": lane["producerMachine"],
            "outputCell": lane.get("outputCell"),
            "governanceConsumers": gs["consumers"],
        })

    return {
        "schemaVersion": "1.0.0",
        "domain": "threat-dynamics",
        "packageVersion": manifest["packageVersion"],
        "step": 8,
        "authority": "Authoring evaluator replays here are offline synthetic gates; the five voting engines (5-of-5) remain the runtime authority.",
        "liveEvidenceRef": "acceptance/live-run-2026-11-26.json",
        "counts": {
            "cases": len(cases),
            "positive": sum(1 for c in cases if c["kind"] == "positive"),
            "negative": sum(1 for c in cases if c["kind"] == "negative"),
            "boundary": sum(1 for c in cases if c["kind"] == "boundary"),
            "machinesCovered": len({c["machineId"] for c in cases}),
            "publishedLanesChecked": len(lane_checks),
        },
        "publishedLaneChecks": lane_checks,
        "cases": cases,
    }


def render(doc: dict) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    check = "--check" in sys.argv[1:]
    text = render(build_cases())
    if check:
        if not ACC_OUT.is_file() or ACC_OUT.read_text() != text:
            print(f"stale: {ACC_OUT.relative_to(PKG)}")
            print("acceptance: run tools/build_acceptance.py")
            return 1
        print("acceptance: up to date")
        return 0
    ACC_OUT.parent.mkdir(parents=True, exist_ok=True)
    ACC_OUT.write_text(text)
    print(f"wrote {ACC_OUT.relative_to(PKG)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
