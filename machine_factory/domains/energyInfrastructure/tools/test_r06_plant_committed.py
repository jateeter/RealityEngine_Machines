import copy,hashlib,unittest
import test_r06_intent_pending as f04
from process_reconciliation import journal_sha
from r06_order_audit import ROOT
from run_r06_plant_committed import validate_checkpoint
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class PlantCommittedTests(unittest.TestCase):
    def checkpoint(self):
        v=f04.IntentPendingTests().checkpoint();receipt={'applied':True,'replayed':False,'observation':{'revision':'after'},'stateBinding':{'matched':True},'simulationOnly':True,'controlAction':'DENY'}
        journal={'events':[{'operation':'STEP','payload':copy.deepcopy(v['intentCommand']['command']),'previousSHA256':'opening','eventSHA256':'event','receipt':receipt}],'headSHA256':'event'}
        sha=journal_sha(journal)
        v.update(kind='R06_PLANT_COMMITTED_CRASH_CHECKPOINT',phase='PLANT_COMMITTED_BEFORE_INTENT_ACK_BODY',plantEventCount=1,adapterCalls=1,intentAckBodyCalls=0,
          openingHeadSHA256='opening',preparedOpeningJournalSHA256=v['journalSHA256'],plantJournal=journal,committedJournalSHA256=sha,committedStateSHA256='after-state',
          adapterResponse={'beforeStateSHA256':v['stateSHA256'],'receipt':copy.deepcopy(receipt),'after':{'revision':'after'}},plantObservation={'revision':'after'},
          transactionAudit=[{'event':'BEGIN','beforeJournalSHA256':v['journalSHA256']},{'event':'CANDIDATE_UPDATED','candidateSHA256':sha,'transactionReadbackMatched':True},{'event':'COMMITTED'}])
        return v
    def inspection(self):
        v=f04.IntentPendingTests().inspection();v.update(plantEventCount=1,plantCompletionPreserved=True,readOnlyReconciliation={'result':'MATCHING_SIMULATED_COMPLETION_FOUND','permissionRestored':False,'commandRetried':False});return v
    def test_exact_committed_unacknowledged_boundary(self):validate_checkpoint(self.checkpoint());validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True)
    def test_missing_duplicate_or_uncommitted_effect_refused(self):
        for key,value in [('plantEventCount',0),('plantEventCount',2),('adapterCalls',0),('intentAckBodyCalls',1)]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
        v=self.checkpoint();v['transactionAudit'][-1]['event']='ROLLED_BACK'
        with self.assertRaises(ValueError):validate_checkpoint(v)
    def test_wrong_command_receipt_or_readback_refused(self):
        for label,mutate in [('command',lambda v:v['plantJournal']['events'][0]['payload'].update(id='other')),('readback',lambda v:v.update(plantObservation={'revision':'wrong'})),('digest',lambda v:v.update(committedJournalSHA256='other')),('no-state-change',lambda v:v.update(committedStateSHA256=v['stateSHA256'])),('ack',lambda v:v['intent'].update(receiptSHA256='ack'))]:
            v=self.checkpoint();mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_inspection_cannot_retry_ack_or_clear_pending(self):
        for key,value in [('plantCompletionPreserved',False),('plantEventCount',0),('intentState','ACKNOWLEDGED'),('commandDispatched',True)]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True,plant_committed=True)
        for key in ['permissionRestored','commandRetried']:
            v=self.inspection();v['readOnlyReconciliation'][key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True,plant_committed=True)
    def test_committed_and_precommit_windows_cannot_substitute(self):
        v={'kind':'R06_PLANT_COMMITTED_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True)
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True,intent_pending=True)
        with self.assertRaises(ValueError):validate_inspection(self.inspection(),action_pending=True,intent_pending=True)

if __name__=='__main__':unittest.main()
