import copy,hashlib,unittest
import test_r06_service_ack as f07
from r06_order_audit import ROOT
from run_r06_source_removed import validate_checkpoint
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class SourceRemovedTests(unittest.TestCase):
    def checkpoint(self):
        v=f07.ServiceAckTests().checkpoint();expired=copy.deepcopy(v['postServiceAckSource']['inactiveSource']);removed={'sourceId':expired['sourceId'],'registered':False,'source':None}
        denial=copy.deepcopy(v['postServiceAckSource']['attempts'][0])
        v.update(kind='R06_SOURCE_REMOVED_CRASH_CHECKPOINT',phase='SOURCE_REMOVED_BEFORE_DURABLE_RETIRED',serviceRetireBodyCalls=1,retiredTransitionBodyCalls=0,nativeSource=removed,
          removalEvent={'event':'ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED','expired':expired,'expiredNativeAttempt':denial,'retired':copy.deepcopy(removed)},afterRemovalAttempts=[copy.deepcopy(denial),copy.deepcopy(denial)])
        return v
    def inspection(self):
        v=f07.ServiceAckTests().inspection();v.update(originalSourceRemovalCheckpointVerified=True,originalSourceRemovalScope='OWNER_CPP_CORE_BEFORE_OWNER_DEATH',retiredTransitionPerformedByInspector=False);return v
    def test_exact_removed_source_before_retired(self):validate_checkpoint(self.checkpoint());validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True)
    def test_registered_or_different_source_refused(self):
        for label,mutate in [('registered',lambda v:v['nativeSource'].update(registered=True)),('source-present',lambda v:v['nativeSource'].update(source={})),('identity',lambda v:v['removalEvent']['expired'].update(sourceId='other'))]:
            v=self.checkpoint();mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_missing_removal_or_retired_transition_refused(self):
        for key,value in [('serviceRetireBodyCalls',0),('retiredTransitionBodyCalls',1)]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
        v=self.checkpoint();v['service'][0]['stage']='RETIRED'
        with self.assertRaises(ValueError):validate_checkpoint(v)
    def test_post_removal_callback_or_invocation_refused(self):
        for key,value in [('simulationInvoked',True),('simulationCallbacks',5)]:
            v=self.checkpoint();v['afterRemovalAttempts'][1][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_inspection_cannot_retire_or_claim_external_absence(self):
        for key,value in [('originalSourceRemovalCheckpointVerified',False),('originalSourceRemovalScope','EXTERNAL_UNIVERSE'),('retiredTransitionPerformedByInspector',True),('serviceRetirementPerformed',True),('serviceStage','RETIRED')]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True)
    def test_pre_removal_checkpoint_cannot_substitute(self):
        v={'kind':'R06_SOURCE_REMOVED_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True)
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
        with self.assertRaises(ValueError):validate_checkpoint(f07.ServiceAckTests().checkpoint())

if __name__=='__main__':unittest.main()
