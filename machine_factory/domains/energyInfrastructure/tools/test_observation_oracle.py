from projection_tls_fixture import fixture as projection_fixture
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import observation_inbox as inbox
from build_observation_oracle import ROOT,check
from screen_observation_oracle import screen
import test_simulator_evidence as signed_tests
from test_simulator_evidence import ACQUIRED
from simulator_evidence import sign

class ObservationOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(projection_fixture())
        template=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text());cls.observations=inbox.project(template)
    def test_reproduction_and_independent_fixture_values(self):
        self.assertEqual(check(ROOT),[]);before=deepcopy(self.observations);result,report=screen(before)
        self.assertEqual(before,self.observations);self.assertTrue(result['allDataEligible']);self.assertEqual(report['disposition'],'PASS_WITHIN_FIXTURE_RANGES');self.assertFalse(report['physicalTruthVerified']);self.assertFalse(report['signerMayOverride'])
    def test_inclusive_ranges_and_adjacent_values(self):
        profile=json.loads((ROOT/'assets/independent-observation-oracle.json').read_text())
        from decimal import Decimal
        for i,rule in enumerate(profile['rules']):
            for value,eligible in [(rule['minimum'],True),(rule['maximum'],True),(str(Decimal(rule['minimum'])-Decimal('0.0000001')),False),(str(Decimal(rule['maximum'])+Decimal('0.0000001')),False)]:
                with self.subTest(point=rule['pointName'],value=value):
                    source=deepcopy(self.observations);source['observations'][i]['value']=value;r,report=screen(source)
                    self.assertEqual(r['observations'][i]['dataEligible'],eligible);self.assertEqual(r['allDataEligible'],eligible)
                    if not eligible:self.assertIsNone(r['observations'][i]['value']);self.assertEqual(r['observations'][i]['rawValue'],source['observations'][i]['rawValue']);self.assertIn('OUTSIDE_SYNTHETIC_SCENARIO_RANGE',r['observations'][i]['reasons'])
    def test_correctly_formatted_false_voltage_is_held_with_signed_quality_intact(self):
        source=deepcopy(self.observations);source['observations'][1]['value']='1000';r,report=screen(source)
        self.assertEqual(r['sourceQuality'],'GOOD');self.assertFalse(r['allDataEligible']);self.assertIsNone(r['observations'][1]['value']);self.assertTrue(r['observations'][0]['dataEligible']);self.assertEqual(report['disposition'],'HOLD')
    def test_unqualified_input_never_promoted(self):
        source=deepcopy(self.observations);source['observations'][0].update(value=None,dataEligible=False,reasons=['SOURCE_QUALITY_NOT_GOOD']);source['allDataEligible']=False
        result,report=screen(source);self.assertFalse(result['observations'][0]['dataEligible']);self.assertEqual(report['findings'][0]['reason'],'INPUT_NOT_ELIGIBLE')
    def test_context_and_voltage_reference_cannot_be_substituted(self):
        for key,value in [('meterAssetId','other'),('boundaryId','PV_AC'),('functionProjectionId','other'),('bindingProfileSHA256','0'*64),('controlAction','ALLOW'),('nativeSourceWritten',True)]:
            source=deepcopy(self.observations);source[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):screen(source)
        source=deepcopy(self.observations);source['observations'][1]['aspect']=source['observations'][2]['aspect']
        with self.assertRaises(ValueError):screen(source)
    def test_invalid_numeric_values_cannot_reach_decimal_comparison(self):
        for value in ['NaN','Infinity','1e3','0'*65,1000,None]:
            source=deepcopy(self.observations);source['observations'][0]['value']=value
            with self.subTest(value=value),self.assertRaises(ValueError):screen(source)
    def test_range_profile_cannot_be_relaxed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'assets').mkdir();profile=json.loads((ROOT/'assets/independent-observation-oracle.json').read_text());profile['rules'][1]['maximum']='10000'
            (root/'assets/independent-observation-oracle.json').write_text(json.dumps(profile));(root/'assets/bedes-electrical-binding.json').write_bytes((ROOT/'assets/bedes-electrical-binding.json').read_bytes())
            self.assertTrue(check(root))
            with self.assertRaises(ValueError):screen(self.observations,root)
    def test_plausible_false_data_remains_an_explicit_coverage_limit(self):
        source=deepcopy(self.observations);source['observations'][1]['value']='231';r,report=screen(source);self.assertTrue(r['allDataEligible']);self.assertFalse(report['physicalTruthVerified'])

# Reuse signature-fixture helpers without re-running the existing evidence test cases.
class SignedFalseObservationTests(unittest.TestCase):
    setUpClass=classmethod(signed_tests.SimulatorEvidenceTests.setUpClass.__func__)
    tearDownClass=classmethod(signed_tests.SimulatorEvidenceTests.tearDownClass.__func__)
    setUp=signed_tests.SimulatorEvidenceTests.setUp
    statement=signed_tests.SimulatorEvidenceTests.statement
    poll=signed_tests.SimulatorEvidenceTests.poll
    consume=signed_tests.SimulatorEvidenceTests.consume
    def test_real_valid_signature_cannot_override_independent_range(self):
        import hashlib
        from test_observation_inbox import readback
        block=bytearray.fromhex(self.block);block[14:16]=(10000).to_bytes(2,'big');self.block=block.hex()
        result=readback();result['blockHex']=self.block;result['transport']['peerCertificateSHA256']=self.pin
        with patch.object(inbox,'read_block',return_value=result),patch.object(inbox,'now',return_value=ACQUIRED):self.store.poll(9000,None)
        evidence=sign(self.statement(),self.key);accepted=self.consume(evidence)
        self.assertTrue(accepted['simulatorEvidenceVerified']);self.assertEqual(accepted['observations']['sourceQuality'],'GOOD');self.assertFalse(accepted['observations']['allDataEligible']);self.assertEqual(accepted['plausibility']['disposition'],'HOLD')
        voltage=accepted['observations']['observations'][1];self.assertEqual(voltage['rawValue'],10000);self.assertIsNone(voltage['value']);self.assertIn('OUTSIDE_SYNTHETIC_SCENARIO_RANGE',voltage['reasons']);self.assertEqual(self.store.inspect()['consumed'],1)
    def test_screen_failure_rolls_back_evidence_and_consumption(self):
        self.poll()
        with patch('screen_observation_oracle.screen',side_effect=ValueError('oracle drift')),self.assertRaises(ValueError):self.consume(sign(self.statement(),self.key))
        self.assertEqual(self.store.inspect()['consumed'],0)
