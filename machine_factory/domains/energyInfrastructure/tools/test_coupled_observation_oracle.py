"""Explicit coupled collector profile; no signer or caller can relax its bounds."""
from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from projection_tls_fixture import fixture
from durable_storage import DurableStorageStore,ROOT
from ac01_electrical import initialization
from observation_inbox import project,configuration
from screen_observation_oracle import screen
from draft_observation_sources import draft


class CoupledOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(fixture())
        tmp=cls.enterClassContext(tempfile.TemporaryDirectory())
        store=DurableStorageStore.create(Path(tmp)/'plant','coupled.oracle',initialization())
        reading=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())
        reading['blockHex']=store.observe()['blockHex'];cls.observations=project(reading)

    def test_actual_coupled_reading_uses_its_own_predeclared_oracle(self):
        old,old_report=screen(self.observations);self.assertFalse(old['allDataEligible'])
        observed,report=screen(self.observations,reading_profile='REF01_COUPLED')
        self.assertTrue(observed['allDataEligible']);self.assertFalse(report['physicalTruthVerified'])
        result=draft(observed,True,report,reading_profile='REF01_COUPLED')
        self.assertEqual(result['states']['aggregate'],'ELIGIBLE')
        self.assertFalse(result['activationAllowed'])

    def test_foreign_oracle_report_cannot_be_selected_by_a_caller_flag(self):
        observed,report=screen(self.observations,reading_profile='REF01_COUPLED')
        with self.assertRaises(ValueError):draft(observed,True,report)
        _,old=screen(self.observations)
        with self.assertRaises(ValueError):draft(observed,True,old,reading_profile='REF01_COUPLED')

    def test_false_voltage_and_unqualified_quality_remain_held(self):
        for change in [('value','1000'),('value',None)]:
            observed=deepcopy(self.observations)
            if change[1] is None:
                observed['sourceQuality']='UNKNOWN';observed['observations'][1].update(value=None,dataEligible=False,reasons=['SOURCE_QUALITY_NOT_GOOD'])
            else:observed['observations'][1]['value']=change[1]
            value,report=screen(observed,reading_profile='REF01_COUPLED')
            self.assertFalse(value['allDataEligible']);self.assertEqual(report['disposition'],'HOLD')

    def test_unknown_profile_refuses_and_config_pins_the_coupled_oracle(self):
        with self.assertRaises(ValueError):screen(self.observations,reading_profile='caller-approved')
        c=configuration('a'*64,30000,simulator_epoch='coupled.oracle',reading_profile='REF01_COUPLED')
        self.assertIn('assets/coupled-observation-oracle.json',c['sourcePins'])
        self.assertIn('assets/ac01-electrical-profile.json',c['sourcePins'])


if __name__=='__main__':unittest.main()
