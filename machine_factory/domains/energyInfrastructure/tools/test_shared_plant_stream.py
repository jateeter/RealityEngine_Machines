import hashlib
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from durable_storage import ROOT, DurableStorageStore
from shared_plant_stream import SharedPlantSnapshot

class SharedStreamTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        raw=(ROOT/'assets/storage-device-opening-profile.json').read_bytes()
        self.store=DurableStorageStore.create(Path(self.temp.name)/'plant','shared.stream.test',
            {'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(raw).hexdigest()})
        self.snapshot=SharedPlantSnapshot.capture(self.store)

    def test_meter_and_snapshot_copy_binding(self):
        original=self.snapshot.body;self.snapshot.verify_meter(original['qualificationBlockHex'])
        original['observation']['blockHex']='0000'
        with self.assertRaises(ValueError):self.snapshot.verify_meter(original['observation']['blockHex'])
        self.assertNotEqual(self.snapshot.body['observation']['blockHex'],'0000')

    def test_qualification_overlay_preserves_all_plant_registers_except_declared_generic_points(self):
        import json
        body=self.snapshot.body;raw=bytes.fromhex(body['observation']['blockHex']);qualified=bytes.fromhex(body['qualificationBlockHex'])
        points=json.loads((ROOT/'assets/bedes-electrical-binding.json').read_text())['points']
        allowed={at for entry in points for field in ['point','scale'] for at in [2*entry[field]['offset'],2*entry[field]['offset']+1]}
        self.assertEqual(len(raw),len(qualified));self.assertNotEqual(raw,qualified)
        self.assertTrue(all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,qualified))))
        self.assertEqual(body['electricalFieldOrigin'],'PINNED_GENERIC_FIXTURE_NOT_PLANT_DYNAMICS')

    def test_protection_storage_quantities_cannot_be_substituted(self):
        sample=self.snapshot.protection_sample(123)
        self.snapshot.verify_protection(sample)
        self.assertEqual(sample['storagePowerKw'],'-4');self.assertEqual(sample['pccImportKw'],'6')
        for key in ['stateSHA256','storedEnergyKWh','storagePowerKw','pccImportKw']:
            bad={**sample,key:'substituted'}
            with self.subTest(key=key),self.assertRaises(ValueError):self.snapshot.verify_protection(bad)
        # A real electrical fault must reach the independent relay, not be hidden.
        self.snapshot.verify_protection({**sample,'frequencyHz':'61'})

    def test_accounting_requires_same_governed_transition_and_wire_endpoints(self):
        self.store.step({'id':'scoped-ramp-charge','storagePowerKw':'-1','expectedStateSHA256':self.snapshot.body['stateSHA256']})
        journal=self.store.export();self.snapshot.verify_journal(journal)
        variants=[]
        x=deepcopy(journal);x['runId']='other';variants.append(x)
        x=deepcopy(journal);x['events'][0]['previousSHA256']='0'*64;variants.append(x)
        x=deepcopy(journal);x['events'][0]['payload']['expectedStateSHA256']='0'*64;variants.append(x)
        x=deepcopy(journal);x['events'][0]['receipt']['meterInterval']['input']['start']['blockHex']='0000';variants.append(x)
        x=deepcopy(journal);x['events'][0]['receipt']['meterInterval']['input']['end']['blockHex']='0000';variants.append(x)
        for x in variants:
            with self.assertRaises(ValueError):self.snapshot.verify_journal(x)
        with self.assertRaises(ValueError):SharedPlantSnapshot.capture(self.store)

    def test_mode_refused_before_any_native_or_network_work(self):
        from run_native_protection_peer import run
        with self.assertRaises(ValueError):run(None,None,None,shared_stream=True)

if __name__=='__main__':unittest.main()
