import json
from pathlib import Path
import shutil
import tempfile
import unittest
from build_storage_continuation import ROOT,outputs,check

class ContinuationFixtureTests(unittest.TestCase):
    def fixture(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);root=Path(temp.name);shutil.copytree(ROOT/'assets',root/'assets');return root
    def test_reproduction(self):
        self.assertEqual(check(ROOT),[]);self.assertEqual(len(outputs(ROOT)),2)
    def test_history_byte_drift(self):
        root=self.fixture();p=root/'assets/storage-carbon-opening-history.json';p.write_text(p.read_text()+'\n');self.assertTrue(check(root))
    def test_checkpoint_claim_drift(self):
        root=self.fixture();p=root/'assets/storage-carbon-continuation.json';x=json.loads(p.read_text());x['openingCheckpoint']['carriedGCO2e']='0';p.write_text(json.dumps(x));self.assertTrue(check(root))

if __name__=='__main__':unittest.main()
