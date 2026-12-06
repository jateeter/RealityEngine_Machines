"""Actual component/profile checks; real native execution is retained separately."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib,json,shutil,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from ac01_dispatch import ROOT,SCENARIO,load_scenario,oracle,prepare_profile,criterion_report
from durable_storage import DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from run_ac01_dispatch import meter
from shared_plant_stream import SharedPlantSnapshot,CommittedPlantSnapshot
from signed_protection_source import SignedProtectionSource
from test_signed_protection_source import SensorKeyFixture
from simulator_evidence import sign
from ac01_utility_source import UtilityRequestSource,statement

class AC01Tests(SensorKeyFixture,unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        opening=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.root/'plant','ac01.component',{'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',
            'profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(opening.read_bytes()).hexdigest()})
        self.scenario,self.sha=load_scenario();self.binding=plant_binding(self.plant)
        self.relay=DurableProtection.create(self.root/'relay',self.binding)
        self.utility=UtilityRequestSource.create(self.root/'utility',self.pin,self.binding)

    def request(self,step):
        request={'ac01Step':step,'ac01ScenarioSHA256':self.sha}
        if type(step) is int and 0<=step<5:
            body=statement(self.binding,self.plant.state_token()['expectedStateSHA256'],journal_sha(self.plant.export()),step,int(time.time()*1000))
            request.update(ac01UtilityDirectory=str(self.root/'utility'),ac01UtilitySignerSHA256=self.pin,
                           ac01UtilityCertificate=self.certificate,ac01UtilityEvidence=sign(body,self.key))
        return request

    def test_fixed_utility_schedule_executes_real_protected_transactions_and_raw_meter_oracle(self):
        source=SignedProtectionSource.create(self.root/'source',self.pin,self.binding,'ac01.component');sequence=[0]
        start=meter(self.plant.observe());expected=oracle(self.scenario)
        for step in range(5):
            before=self.plant.export();state=self.plant.state_token()['expectedStateSHA256']
            snap=SharedPlantSnapshot.capture(self.plant) if step==0 else CommittedPlantSnapshot.capture(self.plant,expected_journal_sha256=journal_sha(before),expected_state_sha256=state)
            def supplier():
                sequence[0]+=1
                return sign({'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE','plantBindingSHA256':self.binding,
                    'epoch':'ac01.component','sequence':sequence[0],'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],
                    'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':10,'sample':snap.protection_sample(10000)},self.key)
            adapter=PreparedProtectedStorageAdapter(self.plant,self.relay,source.provider(supplier,self.certificate,lambda:10000),lambda:10000)
            profile=prepare_profile(adapter,state,journal_sha(before),self.request(step));adapter.prepare(profile.command())
            receipt=adapter.execute(profile.command(),lambda:True)
            self.assertTrue(receipt['receipt']['applied']);self.assertEqual(sequence[0],2*(step+1))
            self.assertEqual([e['event'] for e in adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','COMMITTED'])
            decoded=meter(self.plant.observe());self.assertEqual(decoded['pccKw'],expected[step]['pccKw'])
            self.assertEqual(decoded['importedKWh']-start['importedKWh'],expected[step]['importedKWh'])
            self.assertEqual(decoded['exportedKWh']-start['exportedKWh'],expected[step]['exportedKWh'])
            self.assertEqual(F(self.plant.observe()['storedEnergyKWh']),expected[step]['storedKWh'])
        self.assertEqual(len(self.plant.export()['events']),5)
        self.assertFalse(criterion_report(True)['completeCaseExecuted'])
        self.assertEqual(criterion_report(True)['executionStatus'],'BLOCKED_NOT_EXECUTED')

    def test_preparation_refuses_out_of_order_ordinal_stale_source_and_replay_prefix(self):
        adapter=PreparedProtectedStorageAdapter(self.plant,self.relay,lambda: (_ for _ in ()).throw(AssertionError('No sample during prepare')),lambda:0)
        before=self.plant.export();state=self.plant.state_token()['expectedStateSHA256']
        for request in (self.request(1),self.request(-1),self.request(True),{**self.request(0),'ac01ScenarioSHA256':'0'*64}):
            with self.assertRaises(ValueError):prepare_profile(adapter,state,journal_sha(before),request)
        profile=prepare_profile(adapter,state,journal_sha(before),self.request(0))
        self.plant.step(profile.command())
        with self.assertRaises(ValueError):prepare_profile(adapter,self.plant.state_token()['expectedStateSHA256'],journal_sha(self.plant.export()),self.request(0))

    def test_tripped_persistent_relay_cannot_prepare_a_fresh_command(self):
        from test_independent_protection import sample
        state=self.plant.state_token()['expectedStateSHA256']
        self.relay.evaluate(sample(stateSHA256=state,frequencyHz='61',storedEnergyKWh='3.6',storagePowerKw='-4',pccImportKw='6'),
            {'id':'trip-only','storagePowerKw':'-4','expectedStateSHA256':state},0)
        adapter=PreparedProtectedStorageAdapter(self.plant,self.relay,lambda:None,lambda:0)
        with self.assertRaisesRegex(ValueError,'tripped'):prepare_profile(adapter,state,journal_sha(self.plant.export()),self.request(0))
        self.assertEqual(self.relay.snapshot()['position'],'OPEN');self.assertEqual(len(self.plant.export()['events']),0)

    def test_missing_or_substituted_utility_request_refuses_without_plant_mutation(self):
        adapter=PreparedProtectedStorageAdapter(self.plant,self.relay,lambda:None,lambda:0)
        state=self.plant.state_token()['expectedStateSHA256'];sha=journal_sha(self.plant.export())
        for request in ({'ac01Step':0,'ac01ScenarioSHA256':self.sha},self.request(0)):
            if 'ac01UtilityEvidence' in request:
                request['ac01UtilityEvidence']['statement']['storagePowerKw']='4'
            with self.assertRaises(ValueError):prepare_profile(adapter,state,sha,request)
            self.assertEqual(self.utility.inspect()['nextStep'],0)
            self.assertEqual(len(self.plant.export()['events']),0)

    def test_independent_raw_decoder_rejects_unknown_or_malformed_wire_values(self):
        observation=self.plant.observe();profile=json.loads((ROOT/'assets/sunspec-power-profile.json').read_text());point=next(p for p in profile['models'] if p['modelId']==203)
        for offset,value in [(point['powerOffset'],b'\x80\x00'),(point['scaleOffset'],b'\x7f\xff'),(1,b'\x00\x00')]:
            raw=bytearray.fromhex(observation['blockHex']);raw[offset*2:offset*2+2]=value
            with self.assertRaises(ValueError):meter({**observation,'blockHex':raw.hex()})

    def test_manifest_cannot_drop_criteria_invent_review_or_relabel_step_as_ramp(self):
        clone=self.root/'fixture';clone.mkdir();(clone/'assets').mkdir();(clone/'acceptance').mkdir()
        for name in [SCENARIO,*self.scenario['sourcePins']]:shutil.copy2(ROOT/name,clone/name)
        for mutate in (lambda s:s['criteria'].pop(),lambda s:s.update(engineeringReview='APPROVED'),
                       lambda s:s['criteria'][5].update(partialExecutionObservation=True),
                       lambda s:s['schedule'][2].update(expectedStoredKWh='4.2')):
            value=deepcopy(self.scenario);mutate(value);(clone/SCENARIO).write_text(json.dumps(value))
            with self.assertRaises(ValueError):load_scenario(clone)

    def test_preflight_is_nonzero_blocked_and_starts_no_native_workers_or_adapter(self):
        child=subprocess.run([sys.executable,str(ROOT/'tools/run_ac01_dispatch.py'),'--preflight'],capture_output=True,text=True,timeout=20)
        self.assertEqual(child.returncode,2);result=json.loads(child.stdout)
        self.assertFalse(result['completeCaseExecuted']);self.assertEqual(result['adapterCalls'],0);self.assertEqual(result['nativeWorkersStarted'],0)
        self.assertEqual(sum(c['status']=='BLOCKED_UNQUALIFIED' for c in result['criteria']),4)

if __name__=='__main__':unittest.main()
