"""Independent model checks and corrupted-trace refusal; no invented review."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from ac01_ramp import ROOT,PROFILE,load_profile,simulate,verify_trace,analytical_areas
from run_ac01_ramp import execute,native_targets


class RampTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.trace=simulate()

    def test_time_domain_matches_analytical_oracle_and_settles(self):
        report=verify_trace(self.trace)
        self.assertEqual(report['partialExecutionStatus'],'EXECUTED_PASS')
        self.assertEqual(report['independentNumericChecks'],886)
        self.assertEqual([r['settledAtMs'] for r in report['responseChecks']],[0,3500,3500,1500,3500])
        self.assertEqual([r['maxObservedSlewWPerSecond'] for r in report['responseChecks']],[0,1000,1000,1000,1000])
        totals={k:F(v['numerator'],v['denominator']) for k,v in report['analyticalTotals'].items()}
        self.assertEqual(totals['closingStoredKWh'],F('3.16425'))
        self.assertEqual(totals['importedKWh'],F('2.75')+F(7,3600))
        self.assertEqual(totals['exportedKWh'],F(1,4))
        self.assertEqual(totals['dischargedOutputKWh'],F(5,4))
        self.assertEqual(totals['chargedInputKWh'],F(5,4)+F(7,3600))
        self.assertFalse(report['criterionQualified']);self.assertFalse(report['completeCaseExecuted'])

    def test_charge_discharge_and_pcc_zero_roots_split_directional_energy(self):
        p,_,_=load_profile()
        # -1 -> +2 kW: 0.5 s deadtime, one second to zero, two seconds onward.
        out,charge,imports,exports,power=analytical_areas(F(-1000),F(2000),F(2000),F(7,2),p)
        self.assertEqual((out,charge,imports,exports,power),(F(2000),F(1000),F(6000),F(0),F(2000)))
        # +3 -> 0 kW crosses the PCC import/export root before storage reaches 0.
        out,charge,imports,exports,power=analytical_areas(F(3000),F(0),F(2000),F(7,2),p)
        self.assertEqual((out,charge,imports,exports,power),(F(6000),F(0),F(2000),F(1000),F(0)))

    def test_instant_step_wrong_delay_or_overshoot_cannot_be_ramp_evidence(self):
        for mutate in [lambda t:t['intervals'][1]['samples'][1].update(storagePowerW=-1000),
                       lambda t:t['intervals'][1]['samples'][2].update(storagePowerW=-3750),
                       lambda t:t['intervals'][1]['samples'][15].update(storagePowerW=-750)]:
            bad=deepcopy(self.trace);mutate(bad)
            with self.assertRaises(ValueError):verify_trace(bad)

    def test_energy_loss_import_export_and_total_corruption_refuse(self):
        for key in ['storedEnergyKWh','chargedInputKWh','dischargedOutputKWh','importedKWh','exportedKWh','conversionLossKWh']:
            bad=deepcopy(self.trace);bad['intervals'][2]['samples'][10][key]+=0.001
            with self.subTest(key=key),self.assertRaises(ValueError):verify_trace(bad)
        bad=deepcopy(self.trace);bad['totals']['closingStoredKWh']=3.1625
        with self.assertRaises(ValueError):verify_trace(bad)

    def test_missing_reordered_duplicate_and_nonfinite_samples_refuse(self):
        for mutate in [lambda t:t['intervals'][1]['samples'].pop(2),
                       lambda t:t['intervals'][1]['samples'][2].update(elapsedMs=250),
                       lambda t:t['intervals'][1]['samples'][2].update(storagePowerW=float('nan')),
                       lambda t:t['intervals'][1]['samples'][2].update(storagePowerW=True),
                       lambda t:t.update(completeCaseExecuted=True),
                       lambda t:t['intervals'][0]['samples'][0].update(verified=True)]:
            bad=deepcopy(self.trace);mutate(bad)
            with self.assertRaises(ValueError):verify_trace(bad)

    def test_profile_cannot_invent_review_change_units_or_loosen_tolerances(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p,s,_=load_profile()
            paths={PROFILE,'assets/ac01-dispatch-scenario.json',*p['sourcePins'],*s['sourcePins']}
            for name in paths:
                dst=root/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dst)
            for change in [{'engineeringReview':'APPROVED'},{'powerUnit':'kW'},
                           {'oracleEnergyToleranceKWh':'1'},{'settlingDeadlineMs':900000},
                           {'slewRateWPerSecond':True},{'operationallyAuthorized':True}]:
                (root/PROFILE).write_text(json.dumps({**p,**change}))
                with self.assertRaises(ValueError):load_profile(root)

    def test_replay_requires_report_and_integrity_pin_together(self):
        with self.assertRaises(ValueError):execute(native_report=Path('/nonexistent'))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'report';path.write_text('{}')
            with self.assertRaises(ValueError):native_targets(path,'0'*64)
            with self.assertRaises(ValueError):native_targets(path,hashlib.sha256(path.read_bytes()).hexdigest())

    def test_runner_reports_partial_and_exits_nonzero_for_complete_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'result.json'
            cmd=[sys.executable,str(ROOT/'tools/run_ac01_ramp.py'),'--test-only','--output',str(output)]
            child=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
            self.assertEqual(child.returncode,2,child.stderr)
            report=json.loads(output.read_text());self.assertFalse(report['criterionQualified'])
            self.assertEqual(report['adapterCalls'],0);self.assertEqual(report['completeAcceptancePassesAdded'],0)
            self.assertEqual(report['nativeCommandTargetReplay']['kind'],'PINNED_FIXTURE_TARGETS_ONLY')
            self.assertNotEqual(subprocess.run(cmd,capture_output=True,text=True,timeout=30).returncode,0)


if __name__=='__main__':unittest.main()
