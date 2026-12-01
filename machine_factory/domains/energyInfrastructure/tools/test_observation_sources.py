from projection_tls_fixture import fixture as projection_fixture
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import observation_inbox as inbox
import build_observation_sources as builder
from draft_observation_sources import draft
from screen_observation_oracle import screen
import test_simulator_evidence as signed_tests
from simulator_evidence import sign
ROOT=builder.ROOT
class SourceDraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(projection_fixture())
        reading=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text());cls.observations,cls.report=screen(inbox.project(reading))
    def test_reproduction_layout_and_one_hot_vectors(self):
        self.assertEqual(builder.check(ROOT),[]);before=deepcopy(self.observations);r=draft(self.observations,True,self.report);self.assertEqual(before,self.observations)
        self.assertEqual(r['inputRegion'],{'offset':97984,'length':32});self.assertEqual(len(r['sourceBodies']),17);self.assertEqual(len(r['vector']),32);self.assertEqual(r['vector'][17:],[0]*15)
        for start,length in [(0,3),(3,3),(6,3),(9,3),(12,3),(15,2)]:self.assertEqual(sum(r['vector'][start:start+length]),1)
        self.assertEqual([i for i,v in enumerate(r['vector']) if v],[2,5,8,11,14,16])
        for body in r['sourceBodies']:self.assertFalse(body['active']);self.assertEqual(body['type'],'simulated');self.assertEqual(body['pattern'],'constant');self.assertEqual(body['region']['length'],1);self.assertIn(body['dcOffset'],[0,1])
        self.assertFalse(r['activationAllowed']);self.assertFalse(r['reservationActive']);self.assertFalse(r['nativeSourceWritten']);self.assertTrue(r['snapshotOnlyNoTTL'])
    def test_unknown_source_cannot_be_promoted(self):
        reading=json.loads((ROOT/'assets/electrical-meter-reading.json').read_text());reading['quality']='UNKNOWN';o,report=screen(inbox.project(reading));r=draft(o,False,report)
        self.assertEqual(r['states']['aggregate'],'UNKNOWN');self.assertEqual(r['states']['signature'],'UNVERIFIED');self.assertEqual([i for i,v in enumerate(r['vector']) if v],[0,3,6,9,12,15])
        with self.assertRaises(ValueError):draft(self.observations,False,self.report)
    def test_held_voltage_does_not_assert_aggregate_eligible(self):
        o=deepcopy(self.observations);o['observations'][1]['value']='1000';o,report=screen(o);r=draft(o,True,report)
        self.assertEqual(r['states']['PhV'],'HOLD');self.assertEqual(r['states']['aggregate'],'HOLD');self.assertEqual([i for i,v in enumerate(r['vector']) if v],[2,4,8,11,13,16])
    def test_context_or_claim_injection_rejected(self):
        for key,value in [('meterAssetId','other'),('boundaryId','PV_AC'),('controlAction','ALLOW'),('nativeSourceWritten',True),('allDataEligible',False)]:
            o=deepcopy(self.observations);o[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):draft(o,True,self.report)
        for key,value in [('profileSHA256','0'*64),('physicalTruthVerified',True),('disposition','HOLD')]:
            report=deepcopy(self.report);report[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):draft(self.observations,True,report)
    def test_collisions_fail_before_projection(self):
        occupied=builder.current_occupancy(ROOT.parents[2],ROOT,'energy-infrastructure');occupied['occupied'].append((97984,1))
        with patch.object(builder,'current_occupancy',return_value=occupied):
            with self.assertRaises(ValueError):builder.render(ROOT)
            with self.assertRaises(ValueError):draft(self.observations,True,self.report)
    def test_code_prefix_collision_rejected(self):
        occupied=builder.current_occupancy(ROOT.parents[2],ROOT,'energy-infrastructure');occupied['existing_prefixes'].append('ENI')
        with patch.object(builder,'current_occupancy',return_value=occupied),self.assertRaises(ValueError):builder.render(ROOT)
    def test_binding_cannot_be_activated_or_relocated(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'assets').mkdir();profile=builder.render(ROOT);profile['active']=True;(root/'assets/observation-source-bindings.json').write_text(json.dumps(profile))
            # Pin the expected producer result so this isolated negative test needs no corpus copy.
            with patch('draft_observation_sources.render',return_value=builder.render(ROOT)),self.assertRaises(ValueError):draft(self.observations,True,self.report,root)
    def test_held_numeric_or_eligible_null_contradictions_rejected(self):
        for change in [{'dataEligible':False,'value':'12.5','reasons':['BAD']},{'dataEligible':True,'value':None,'reasons':[]}]:
            o=deepcopy(self.observations);o['observations'][0].update(change)
            with self.assertRaises(ValueError):draft(o,True,self.report)
class SourceInboxTests(unittest.TestCase):
    setUpClass=classmethod(signed_tests.SimulatorEvidenceTests.setUpClass.__func__)
    tearDownClass=classmethod(signed_tests.SimulatorEvidenceTests.tearDownClass.__func__)
    setUp=signed_tests.SimulatorEvidenceTests.setUp
    statement=signed_tests.SimulatorEvidenceTests.statement
    poll=signed_tests.SimulatorEvidenceTests.poll
    consume=signed_tests.SimulatorEvidenceTests.consume
    def test_actual_signed_result_carries_only_inactive_native_bodies(self):
        self.poll();r=self.consume(sign(self.statement(),self.key));self.assertEqual(r['nativeSourceDraft']['states']['aggregate'],'ELIGIBLE');self.assertTrue(all(b['active'] is False for b in r['nativeSourceDraft']['sourceBodies']))
    def test_binding_failure_rolls_back_proof_and_watermark(self):
        self.poll()
        with patch('draft_observation_sources.draft',side_effect=ValueError('binding collision')),self.assertRaises(ValueError):self.consume(sign(self.statement(),self.key))
        self.assertEqual(self.store.inspect()['consumed'],0)
