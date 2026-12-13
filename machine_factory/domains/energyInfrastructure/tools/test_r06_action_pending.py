import copy,hashlib,unittest
from r06_order_audit import ROOT
from run_r06_first_window import validate_inspection,verify_checkpoint_source
from run_r06_action_pending import validate_checkpoint

class ActionPendingTests(unittest.TestCase):
    def checkpoint(self):
        source={'registered':True,'sourceId':'source.1','source':{'active':True}}
        statement={'commandId':'cmd.1','stateSHA256':'state','journalSHA256':'journal','plantBindingSHA256':'plant'}
        receipt={'step':0,'requestSHA256':'request','statement':statement}
        return {'kind':'R06_ACTION_PENDING_CRASH_CHECKPOINT','phase':'ACTION_PENDING_COMMITTED_BEFORE_INTENT_RESERVATION',
          'intentExists':True,'intentState':'EMPTY','intentCommand':None,'intentReserveCalls':0,'commandGateConstructions':0,'plantEventCount':0,
          'writerRevision':'owner','stateSHA256':'state','journalSHA256':'journal','nativeSource':source,
          'utility':{'nextStep':1,'lastReceipt':receipt},
          'service':[{'stage':'ACTION_PENDING','scope':'owner','events':[{'event':'NATIVE_SOURCE_PROVISIONED'},
           {'event':'GOVERNED_ACTION_PENDING','utilityRequestSHA256':'request','command':{'id':'cmd.1','expectedStateSHA256':'state'},
            'plantBindingSHA256':'plant','source':copy.deepcopy(source)}]}]}
    def inspection(self):
        return {'result':'PASS_STOP_INSPECT_NO_REPLAY','plantEventCount':0,'serviceStage':'ACTION_PENDING','intentExists':True,'intentState':'EMPTY','intentReserved':False,
          **{k:True for k in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved']},
          **{k:False for k in ['commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']},
          'nativeColdAttempt':{'simulationInvoked':False,'simulationCallbacks':0}}
    def test_exact_pending_empty_intent_boundary(self):validate_checkpoint(self.checkpoint());validate_inspection(self.inspection(),action_pending=True)
    def test_missing_or_reserved_intent_refused(self):
        for key,value in [('intentExists',False),('intentState','PENDING'),('intentCommand',{}),('intentReserveCalls',1),('commandGateConstructions',1),('plantEventCount',1)]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_unjoined_service_utility_or_source_refused(self):
        for label,mutate in [('scope',lambda v:v['service'][0].update(scope='other')),('request',lambda v:v['service'][0]['events'][-1].update(utilityRequestSHA256='other')),('command',lambda v:v['service'][0]['events'][-1]['command'].update(id='other')),('journal',lambda v:v.update(journalSHA256='other')),('source',lambda v:v['nativeSource']['source'].update(active=False))]:
            v=self.checkpoint();mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_checkpoint(v)
    def test_inspection_cannot_reserve_promote_or_use_prior_stage(self):
        for key,value in [('intentState','PENDING'),('intentReserved',True),('intentExists',False),('serviceStage','PROVISIONED'),('commandDispatched',True),('nativeLeaseRestored',True),('domainAdmission',True)]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True)
        with self.assertRaises(ValueError):validate_inspection(self.inspection())
    def test_checkpoint_kinds_cannot_cross_windows(self):
        v={'kind':'R06_ACTION_PENDING_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True)
        for consumed in [True,False]:
            with self.assertRaises(ValueError):verify_checkpoint_source(v,utility_consumed=consumed)
        v['kind']='R06_ACTUAL_UTILITY_COMMIT_CRASH_CHECKPOINT'
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True)

if __name__=='__main__':unittest.main()
