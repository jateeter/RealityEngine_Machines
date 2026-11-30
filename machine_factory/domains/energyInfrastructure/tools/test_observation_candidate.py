from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_observation_candidate as builder
from verify_observation_candidate import expected,verify
ROOT=builder.ROOT
class ObservationCandidateTests(unittest.TestCase):
    def test_canonical_schema_pattern_rule_and_exhaustive_binary_oracle(self):
        result=verify(ROOT);self.assertEqual(result['binaryInputsChecked'],131072);self.assertEqual(result['matchingPatterns'],97);self.assertFalse(result['runtimeExecutionVerified'])
    def test_reproduction_identity_windows_and_no_dispatch(self):
        self.assertEqual(builder.check(ROOT),[]);machine=builder.render(ROOT)['machine'];self.assertEqual(machine['id'],builder.ID);self.assertEqual(machine['metadata']['category'],'energy-infrastructure');self.assertEqual(machine['metadata']['machineClass'],'signal-monitor')
        self.assertEqual(machine['perceptualMapping'],{'input':{'offset':97984,'length':32},'output':{'offset':98016,'length':16},'bitsPerElement':1})
        meta=machine['metadata'];self.assertFalse(meta['regionReservationActive']);self.assertFalse(meta['runtimeAdmissionPerformed']);self.assertEqual(meta['controlAction'],'DENY')
        for key in ['dispatchableAgent','agentBindings','aiTrigger']:self.assertNotIn(key,meta)
        for key in ['endpoint','dispatch','template']:self.assertNotIn(key,meta['triggerConfig'])
        for seq in machine['sequences']:
            self.assertEqual(len(seq['events']),1);event=seq['events'][0];self.assertTrue(event['isInitial']);output=event['outputEvents'][0]
            self.assertNotIn('action',output['metadata']);self.assertEqual(output['metadata']['operatingAuthority'],'DENY');self.assertEqual(output['vector'][3:],[0]*13)
    def test_invalid_reserved_and_nonbinary_inputs_are_not_declared_matches(self):
        vector=next(row['vector'] for row in builder.rows() if row['aggregate']=='ELIGIBLE')
        for index in range(17,32):
            bad=vector.copy();bad[index]=1;self.assertIsNone(expected(bad))
        for value in [0.5,True,-1,2,'1']:
            bad=vector.copy();bad[0]=value;self.assertIsNone(expected(bad))
        self.assertIsNone(expected(vector[:-1]))
    def test_contradictory_aggregate_or_unverified_eligible_not_matched(self):
        vector=next(row['vector'] for row in builder.rows() if row['aggregate']=='ELIGIBLE')
        bad=vector.copy();bad[12:15]=[1,0,0];self.assertIsNone(expected(bad))
        bad=vector.copy();bad[15:17]=[1,0];self.assertIsNone(expected(bad))
        self.assertIsNone(expected([0]*32))
    def test_duplicate_patterns_caught_by_owner_checker(self):
        spec=importlib.util.spec_from_file_location('ces_owner',ROOT.parents[2]/'scripts/check-one-ces-one-pattern.py');owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        with tempfile.TemporaryDirectory() as td:
            machine=builder.render(ROOT);machine['machine']['sequences'][1]=deepcopy(machine['machine']['sequences'][0]);(Path(td)/(builder.ID+'.json')).write_text(json.dumps(machine));self.assertTrue(owner.violations(Path(td)))
    def test_candidate_mutation_cannot_regenerate_source_binding(self):
        import build_observation_sources as sources
        original=sources.json.loads
        def altered(text,*args,**kwargs):
            value=original(text,*args,**kwargs)
            if isinstance(value,dict) and value.get('machine',{}).get('id')==builder.ID:value['machine']['sequences'][0]['events'][0]['outputEvents'][0]['vector']=[1]*16
            return value
        with patch.object(sources.json,'loads',side_effect=altered),self.assertRaises(ValueError):sources.render(ROOT)
    def test_authored_identity_must_match_actual_candidate_files(self):
        from build_identity_plan import validate,current_occupancy
        decision=json.loads((ROOT/'identity-decision.json').read_text());plan=json.loads((ROOT/'machine-dispositions.json').read_text());imports=json.loads((ROOT/'machine-import-manifest.json').read_text())
        decision['candidateMachinesAuthored']=False;errors=validate(plan,decision,imports,**current_occupancy(ROOT.parents[2],ROOT,'energy-infrastructure'));self.assertTrue(any('authoring claim' in e for e in errors))
