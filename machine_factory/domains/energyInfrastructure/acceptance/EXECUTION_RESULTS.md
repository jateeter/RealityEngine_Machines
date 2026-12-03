# Integrated acceptance execution — 2 December 2026

## Latest boundary-accounting run

Source `67e643ebe52db1d4298fdcd38371626dcb9954f2` produced **5 candidate passes, 0 failures and 38 blocked**: AC26, AC27, AC28, AC29 and AC33. [New report](boundary-execution-results.json) retains exact source and artifact hashes. AC28 uses the predeclared directed two-zone held-power model; its scope excludes storage, loss allocation and a dynamic grid solver. All results remain pending independent review/admission.

## Prior request-bound rerun

A new run at source `34087397d0c1574cfe625871f7b770beb478aa92` produced **4 candidate passes, 0 failures and 39 blocked**. AC26, AC27, AC29 and AC33 passed through the actual mTLS provider and request-bound accounting path. [New report](request-bound-execution-results.json) retains its independent evidence directory and source pins. The initial failed run below remains unchanged. These are pending-review candidate results, not domain admission.

## Initial execution and retained failure

Actual executions at source `343fcd38f133269c8dfada0487950fdf36271bac` produced **3 candidate passes, 1 failure and 39 blocked cases**. These outcomes await independent review and are not domain admission. All required hardware and provider data were synthetic. Operating control remains DENY.

| Case | Outcome | Observation |
|---|---|---|
| AC26 | PASS pending review | Lower intensity (400 to 300 gCO2e/kWh) correctly accompanies higher absolute emissions (200 to 300 gCO2e). |
| AC27 | PASS pending review | Five incompatible gas, scope, signal, reporting and GWP basis substitutions were rejected. |
| AC29 | PASS pending review | Independent meter decoding and exact arithmetic verified unequal-interval weighting, separate exports and undefined zero-import intensity. |
| AC33 | FAIL | Wrong region, interval and rights rejected; UNAPPROVED_REVISION accepted. [Defect #401](https://github.com/jateeter/RealityEngine_Machines/issues/401) tracks evaluator revision authorization. |

The actual Node simulator, meter journal and accounting evaluator exchanged factor data through an actual isolated pinned mTLS HTTPS provider. Python Fraction arithmetic and independent meter-counter decoding supplied the accounting oracle. No unit test count is substituted for an acceptance execution.

A fresh C++ native/protection peer integration also passed its healthy dispatch and refused signed late faults, tampered signatures and replayed samples. Seven negative transport probes were refused. This is supporting evidence, adding zero complete acceptance cases; it does not establish deployed quorum or all-conduit commissioning.

[Machine-readable results](execution-results.json) record all 43 dispositions, source and external pins, artifact hashes and the retained private evidence directory. Raw inputs/results and the supporting probe are retained at `/private/tmp/ei-integrated-acceptance.4bPmEn`; ephemeral private PKI is excluded from publication. Preserve that directory for review; the source report hashes alone cannot reproduce its contents.

## Remaining execution blockers

AC01–AC25 require complete integrated scenario drivers and independent control/service/readback oracles beyond the bounded existing component paths. AC28 needs production and consumption series; AC30 opening storage-carbon lineage and auxiliary losses; AC31 an approved counterfactual; AC32 qualified control continuation through provider loss. AC34–AC35 need carbon proposals and revisions bound to authorized dispatch receipts. AC36–AC39 need actual approved retrieval/model/artifact paths. AC40 needs complete conduit commissioning and dispositions. AC41–AC43 need exact-source follower/admission, independent review and incident requalification evidence. Per-case dispositions are recorded in the JSON report.

The immediate next step is #401: define and enforce authorized revision binding in the evaluator, retain this failure, then rerun AC33 against the new source. Other cases must not be marked passed merely because a narrower component probe succeeds.

## Reproduction

Use a new private external work directory and the source checkpoint above. Run `python3 machine_factory/domains/energyInfrastructure/tools/run_integrated_accounting.py --help` for sibling-source arguments. The supporting probe is `run_native_protection_peer.py --test-only --cpp-root ../RealityEngine_CPP --ci-root ../RealityEngine_CI --localai-root ../localAIStack`. Both require isolated loopback networking and the existing qualified TLS toolchain. The accounting runner's JSON case counts are authoritative; its original CLI exit status alone is not an acceptance gate.

The dated cases.json and legacy completion diagnostic remain the original planning/admission baseline. They do not supersede this actual execution history. No independently admitted receipts or physical certification are asserted.
