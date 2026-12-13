import copy,hashlib,tempfile,unittest
from pathlib import Path
import test_r06_plant_committed as f05
from command_intent_store import CommandIntentStore,digest
from r06_order_audit import ROOT
from run_r06_intent_ack import read_ack_receipt,validate_checkpoint
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class IntentAckTests(unittest.TestCase):
    def checkpoint(self):
        v=f05.PlantCommittedTests().checkpoint();v.update(kind='R06_INTENT_ACK_CRASH_CHECKPOINT',phase='INTENT_ACK_COMMITTED_BEFORE_SERVICE_ACK',intentAckBodyCalls=1,serviceAckBodyCalls=0,intentState='ACKNOWLEDGED',intentReceipt=copy.deepcopy(v['adapterResponse']))
        v['intent'].update(state='ACKNOWLEDGED',receiptSHA256=digest(v['adapterResponse']));return v
    def inspection(self):
        v=f05.PlantCommittedTests().inspection();v.update(intentState='ACKNOWLEDGED',intentAckReceiptPreserved=True,intentAckRewriteRefused=True,intentAcksPerformedByInspector=0,serviceAcksPerformedByInspector=0);return v
    def test_exact_ack_before_service_ack_boundary(self):validate_checkpoint(self.checkpoint());validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
    def test_missing_ack_or_completed_service_refused(self):
        for key,value in [('intentAckBodyCalls',0),('serviceAckBodyCalls',1),('intentState','PENDING')]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
        v=self.checkpoint();v['service'][0]['stage']='ACKNOWLEDGED'
        with self.assertRaises(ValueError):validate_checkpoint(v)
    def test_changed_stored_receipt_or_digest_refused(self):
        for key,value in [('intentReceipt',{}),('intent',{'state':'ACKNOWLEDGED','receiptSHA256':'wrong','commandSHA256':'wrong'})]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_real_ack_reopen_and_both_overwrite_probes_refuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            v=self.checkpoint();scope='a'*64;directory=Path(tmp)/'intent';ledger=CommandIntentStore.create(directory,scope)
            ledger.reserve(v['intentCommand']);ledger.acknowledge(v['intentCommand'],v['adapterResponse'])
            reopened=CommandIntentStore(directory,scope);before=reopened.inspect()
            self.assertEqual(read_ack_receipt(reopened),v['adapterResponse'])
            for receipt in [v['adapterResponse'],{'replacement':'negative-only'}]:
                with self.assertRaisesRegex(ValueError,'No matching pending command'):reopened.acknowledge(v['intentCommand'],receipt)
            self.assertEqual(reopened.inspect(),before);self.assertEqual(read_ack_receipt(reopened),v['adapterResponse'])
    def test_inspection_cannot_ack_resume_or_erase_receipt(self):
        for key,value in [('intentAckReceiptPreserved',False),('intentAckRewriteRefused',False),('intentAcksPerformedByInspector',1),('serviceAcksPerformedByInspector',1),('serviceStage','ACKNOWLEDGED'),('commandDispatched',True)]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
    def test_prior_window_cannot_substitute(self):
        v={'kind':'R06_INTENT_ACK_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True)
        with self.assertRaises(ValueError):validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True)

if __name__=='__main__':unittest.main()
