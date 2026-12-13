import copy,hashlib,unittest
import test_r06_intent_ack as f06
from r06_order_audit import ROOT
from run_r06_service_ack import validate_checkpoint,validate_observation
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class ServiceAckTests(unittest.TestCase):
    def observation(self,active=False):
        source={'registered':True,'sourceId':'source.1','source':{'active':active,'ttlMs':1000}}
        last=copy.deepcopy(source);last['source']['active']=False
        denial={'simulationInvoked':False,'simulationCallbacks':4,'reason':'SOURCE_OR_LEASE_INVALID','controlAction':'DENY'}
        return {'firstSource':source,'inactiveSource':last,'startedMonotonicNs':1,'finishedMonotonicNs':2,
          'order':'OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK' if active else 'INACTIVE_AT_FIRST_POST_SERVICE_ACK_OBSERVATION',
          'attempts':[copy.deepcopy(denial),copy.deepcopy(denial)],'ownerGrantStillActive':True,'explicitSourceRemovalPerformed':False,'dedicatedTTLOnlyQualification':False}
    def checkpoint(self):
        v=f06.IntentAckTests().checkpoint();v.update(kind='R06_SERVICE_ACK_CRASH_CHECKPOINT',phase='SERVICE_ACK_COMMITTED_BEFORE_EXPLICIT_SOURCE_REMOVAL',serviceAckBodyCalls=1,serviceRetireBodyCalls=0,capabilityCalls=2,postServiceAckSource=self.observation())
        row=v['service'][0];row['stage']='ACKNOWLEDGED';row['events'].append({'event':'ACTUAL_ACTION_ACKNOWLEDGED','intent':copy.deepcopy(v['intent']),'journalHeadSHA256':v['plantJournal']['headSHA256'],'observation':copy.deepcopy(v['plantObservation'])});return v
    def inspection(self):
        v=f06.IntentAckTests().inspection();v.update(serviceStage='ACKNOWLEDGED',serviceAckPreserved=True,serviceRetirementPerformed=False);return v
    def test_exact_service_ack_before_removal(self):validate_checkpoint(self.checkpoint());validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
    def test_both_observed_expiry_orders_retained(self):
        for active in [True,False]:validate_observation(self.observation(active))
        v=self.observation();v['order']='OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK'
        with self.assertRaises(ValueError):validate_observation(v)
    def test_removal_extra_callback_or_authority_loss_refused(self):
        for key,value in [('ownerGrantStillActive',False),('explicitSourceRemovalPerformed',True),('dedicatedTTLOnlyQualification',True)]:
            v=self.observation();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_observation(v)
        for label,mutate in [('removed',lambda v:v['inactiveSource'].update(registered=False)),('callback',lambda v:v['attempts'][1].update(simulationCallbacks=5)),('invoked',lambda v:v['attempts'][0].update(simulationInvoked=True))]:
            v=self.observation();mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_observation(v)
    def test_changed_service_join_or_retirement_refused(self):
        for label,mutate in [('retired',lambda v:v.update(serviceRetireBodyCalls=1)),('stage',lambda v:v['service'][0].update(stage='RETIRED')),('join',lambda v:v['service'][0]['events'][-1].update(journalHeadSHA256='other'))]:
            v=self.checkpoint();mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_inspection_cannot_advance_retire_or_restore_authority(self):
        for key,value in [('serviceStage','RETIRED'),('serviceRetirementPerformed',True),('serviceAckPreserved',False),('serviceAcksPerformedByInspector',1),('nativeLeaseRestored',True)]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
    def test_checkpoint_cannot_substitute_for_pre_service_ack(self):
        v={'kind':'R06_SERVICE_ACK_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
        with self.assertRaises(ValueError):validate_inspection(self.inspection(),action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)

if __name__=='__main__':unittest.main()
