"""Real durable ramp transactions, signed inputs, restart and rollback boundaries."""
from copy import deepcopy
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import tempfile
import time
import unittest
from ac01_dynamic import initialization,expectations,q,verify_journal,verify_observation,floor_to
from ac01_dispatch import prepare_profile,capture_snapshot,load_scenario
from ac01_utility_source import UtilityRequestSource,statement
from durable_storage import DurableStorageStore,encode
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from shared_plant_stream import SharedPlantSnapshot,CommittedPlantSnapshot
from signed_protection_source import SignedProtectionSource
from simulator_evidence import sign
from test_signed_protection_source import SensorKeyFixture
from command_intent_store import CommandIntentStore


class DynamicTests(SensorKeyFixture,unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.store=DurableStorageStore.create(self.root/'plant','dynamic.component',initialization())
        self.binding=plant_binding(self.store);self.relay=DurableProtection.create(self.root/'relay',self.binding)
        self.utility=UtilityRequestSource.create(self.root/'utility',self.pin,self.binding)

    def request(self,step):
        return {'ac01Step':step,'ac01ScenarioSHA256':load_scenario()[1],'ac01DynamicRamp':True,
                'journalSHA256':journal_sha(self.store.export()),'stateSHA256':self.store.state_token()['expectedStateSHA256'],
                'ac01UtilityDirectory':str(self.root/'utility'),'ac01UtilitySignerSHA256':self.pin,
                'ac01UtilityCertificate':self.certificate,'ac01UtilityEvidence':sign(statement(self.binding,
                self.store.state_token()['expectedStateSHA256'],journal_sha(self.store.export()),step,int(time.time()*1000)),self.key)}

    def adapter(self,step,late_fault=False):
        request=self.request(step);snapshot=capture_snapshot(request,self.store)
        source=SignedProtectionSource.create(self.root/('sensor-'+str(step)),self.pin,self.binding,'dynamic.'+str(step));sequence=[0]
        def supplier():
            sequence[0]+=1;sample=snapshot.protection_sample(10000)
            if late_fault and sequence[0]==2:sample['frequencyHz']='61'
            return sign({'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE',
                'plantBindingSHA256':self.binding,'epoch':'dynamic.'+str(step),'sequence':sequence[0],
                'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],
                'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':0,'sample':sample},self.key)
        adapter=PreparedProtectedStorageAdapter(self.store,self.relay,source.provider(supplier,self.certificate,lambda:10000),lambda:10000)
        profile=prepare_profile(adapter,request['stateSHA256'],request['journalSHA256'],request)
        return adapter,profile,source,snapshot

    def test_five_signed_protected_dynamic_transactions_restart_and_independent_oracles(self):
        for step in range(5):
            adapter,profile,source,snapshot=self.adapter(step);before=self.store.export()
            adapter.prepare(profile.command());self.assertEqual(self.store.export(),before)
            result=adapter.execute(profile.command(),lambda:True)
            ledger=CommandIntentStore.create(self.root/('intent-'+str(step)),str(step)*64)
            record={'plantBindingSHA256':self.binding,'command':profile.command()}
            ledger.reserve(record);ledger.acknowledge(record,result)
            self.assertEqual(ledger.inspect()['state'],'ACKNOWLEDGED')
            self.assertTrue(result['receipt']['applied']);self.assertEqual(source.inspect()['sequence'],2)
            self.assertEqual([x['event'] for x in adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','COMMITTED'])
            self.store=DurableStorageStore(self.root/'plant','dynamic.component')
            observation=self.store.observe();verify_observation(observation,step)
            self.assertEqual(snapshot.protection_sample(10000)['storedEnergyKWh'],before['events'][-1]['receipt']['observation']['storedEnergyKWh'] if step else '3.600000')
            self.assertEqual(len(result['receipt']['dynamicSamples']),22)
        verified=verify_journal(self.store.export())
        self.assertEqual(verified['independentTrajectoryWireChecks'],990)
        self.assertEqual(verified['independentRampNumericChecks'],886)
        self.assertEqual(self.store.observe()['storedEnergyKWh'],'3.164250')
        self.assertFalse(verified['criterionQualified'])

    def test_held_mode_substitution_refuses_before_utility_consumption(self):
        request=self.request(0);request['ac01DynamicRamp']=False
        with self.assertRaises(ValueError):capture_snapshot(request,self.store)
        adapter=PreparedProtectedStorageAdapter(self.store,self.relay,lambda:None,lambda:0)
        with self.assertRaises(ValueError):prepare_profile(adapter,request['stateSHA256'],request['journalSHA256'],request)
        self.assertEqual(self.utility.inspect()['nextStep'],0)

    def test_late_authority_refusal_rolls_back_dynamic_candidate_and_request_stays_consumed(self):
        adapter,profile,_,_=self.adapter(0);before=self.store.export();adapter.prepare(profile.command());calls=[]
        def authorize():calls.append(1);return len(calls)==1
        with self.assertRaises(ValueError):adapter.execute(profile.command(),authorize)
        self.assertEqual(self.store.export(),before);self.assertEqual(self.utility.inspect()['nextStep'],1)
        self.assertEqual([x['event'] for x in adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK'])
        with self.assertRaises(ValueError):adapter.execute(profile.command(),lambda:True)
        reopened=DurableStorageStore(self.root/'plant','dynamic.component');self.assertEqual(reopened.export(),before)

    def test_late_signed_frequency_trip_rolls_back_and_persists_open_relay(self):
        adapter,profile,source,_=self.adapter(0,late_fault=True);before=self.store.export();adapter.prepare(profile.command())
        with self.assertRaises(ValueError):adapter.execute(profile.command(),lambda:True)
        self.assertEqual(source.inspect()['sequence'],2);self.assertEqual(self.store.export(),before)
        self.assertEqual(DurableProtection(self.root/'relay',self.binding).snapshot()['position'],'OPEN')
        self.assertEqual(self.utility.inspect()['nextStep'],1)

    def test_journal_reconstruction_refuses_corrupted_exact_state_even_with_new_digest(self):
        adapter,profile,_,_=self.adapter(0);adapter.prepare(profile.command());adapter.execute(profile.command(),lambda:True)
        bad=self.store.export();bad['events'][0]['receipt']['dynamicSamples'][3]['exactStoredEnergyKWh']['numerator']='1'
        # Rehash the event and stored payload: semantic replay must still refuse.
        import hashlib
        event=bad['events'][0];event['eventSHA256']=hashlib.sha256(encode({k:v for k,v in event.items() if k!='eventSHA256'}).encode()).hexdigest();bad['headSHA256']=event['eventSHA256']
        raw=encode(bad)
        with closing(sqlite3.connect(self.store.path)) as c:
            c.execute('UPDATE journal SET payload=?,digest=?',(raw,hashlib.sha256(raw.encode()).hexdigest()));c.commit()
        with self.assertRaises(ValueError):DurableStorageStore(self.root/'plant','dynamic.component')

    def test_oracle_refuses_relabelled_dynamic_energy_or_wire_rounding(self):
        for step in range(5):
            adapter,profile,_,_=self.adapter(step);adapter.prepare(profile.command());adapter.execute(profile.command(),lambda:True)
        good=self.store.export()
        for mutate in (lambda j:j['events'][2]['receipt']['observation'].update(storedEnergyKWh='4.100000'),
                       lambda j:j['events'][2]['receipt']['dynamicSamples'][-1].update(protectionStoredEnergyKWh='4.103487'),
                       lambda j:j['events'][2]['receipt']['dynamicSamples'][-1].update(blockHex=j['events'][0]['receipt']['observation']['blockHex'])):
            bad=deepcopy(good);mutate(bad)
            with self.assertRaises(ValueError):verify_journal(bad)

    def test_nonfixture_target_cannot_mutate_dynamic_state(self):
        before=self.store.export()
        for command in [{'id':'other','storagePowerKw':'-4'},{'id':'ac01.utility.0','storagePowerKw':'-1'}]:
            with self.assertRaises(ValueError):self.store.step({**command,'expectedStateSHA256':self.store.state_token()['expectedStateSHA256']})
            self.assertEqual(self.store.export(),before)


if __name__=='__main__':unittest.main()
