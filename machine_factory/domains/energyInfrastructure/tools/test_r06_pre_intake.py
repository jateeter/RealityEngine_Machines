import copy,hashlib,unittest
from r06_order_audit import ROOT
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class PreIntakeTests(unittest.TestCase):
    def good(self):
        return {'result':'PASS_STOP_INSPECT_NO_REPLAY','plantEventCount':0,'serviceStage':'PROVISIONED',
          'utilityState':{'nextStep':0,'lastEvaluationMs':-1,'lastReceipt':None},
          **{k:True for k in ['utilityUnconsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved']},
          **{k:False for k in ['utilityConsumedPreserved','utilityReplayRefused','utilityReplayProbePerformed','intentExists','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']},
          'nativeColdAttempt':{'simulationInvoked':False,'simulationCallbacks':0}}
    def test_pristine_stopped_state(self):validate_inspection(self.good(),utility_consumed=False)
    def test_consumption_and_replay_claims_refused(self):
        for key in ['utilityConsumedPreserved','utilityReplayRefused','utilityReplayProbePerformed']:
            value=self.good();value[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(value,utility_consumed=False)
    def test_advanced_step_receipt_or_clock_refused(self):
        for key,value in [('nextStep',1),('lastReceipt',{}),('lastEvaluationMs',0)]:
            result=self.good();result['utilityState'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(result,utility_consumed=False)
    def test_windows_cannot_exchange_checkpoints_or_verdicts(self):
        value={'kind':'R06_PRE_INTAKE_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(value,utility_consumed=False)
        with self.assertRaises(ValueError):verify_checkpoint_source(value)
        with self.assertRaises(ValueError):validate_inspection(self.good())
        value['kind']='R06_ACTUAL_UTILITY_COMMIT_CRASH_CHECKPOINT'
        with self.assertRaises(ValueError):verify_checkpoint_source(value,utility_consumed=False)
    def test_action_and_authority_promotion_refused(self):
        for key in ['intentExists','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']:
            result=self.good();result[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(result,utility_consumed=False)

if __name__=='__main__':unittest.main()
