import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from build_storage_device_opening import ROOT,outputs,check
from durable_storage import DurableStorageStore

class BoundOpeningTests(unittest.TestCase):
    def test_fixture_reproduction_and_drift(self):
        self.assertEqual(check(ROOT),[]);self.assertEqual(len(outputs(ROOT)),4)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);shutil.copytree(ROOT/'assets',root/'assets');p=root/'assets/storage-device-opening-profile.json';x=json.loads(p.read_text());x['carriedGCO2e']='0';p.write_text(json.dumps(x));self.assertTrue(check(root))
    def test_sqlite_restart_restores_bound_initialization_and_exactly_once_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            raw=(ROOT/'assets/storage-device-opening-profile.json').read_bytes();selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(raw).hexdigest()}
            store=DurableStorageStore.create(Path(d)/'store','bound.sqlite',selector)
            self.assertEqual(store.observe()['storedEnergyKWh'],'3.600000');token=store.state_token()['expectedStateSHA256']
            command={'id':'ramp','storagePowerKw':'-1','expectedStateSHA256':token};self.assertTrue(store.step(command)['applied'])
            restored=DurableStorageStore(Path(d)/'store','bound.sqlite');self.assertEqual(restored.observe()['storedEnergyKWh'],'3.825000');self.assertEqual(restored.observe()['openingInitialization']['carriedGCO2e'],'400')
            before=restored.export();self.assertTrue(restored.step(command)['replayed']);self.assertEqual(restored.export(),before)

if __name__=='__main__':unittest.main()
