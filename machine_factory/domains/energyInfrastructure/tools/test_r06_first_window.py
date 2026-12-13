import copy
from pathlib import Path
import shutil,tempfile,unittest
from r06_order_audit import ROOT,audit
from run_r06_first_window import validate_inspection

class RecoveryWindowTests(unittest.TestCase):
    def test_actual_order_and_all_ten_planned_windows_retained(self):
        result=audit();self.assertEqual(len(result['windows']),10)
        self.assertEqual(result['windows'][0]['applicability'],'REMAP_CURRENT_ORDER')
        self.assertFalse(result['allWindowsQualified']);self.assertFalse(result['automaticRetryAllowed'])
    def test_changed_order_refuses_the_old_window_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in audit()['sourceSHA256']:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,p)
            p=root/'tools/restarted_owner_qualification.py';s=p.read_text().replace('def owner(request):','def owner(request):\n    prepare_owner()');p.write_text(s)
            with self.assertRaisesRegex(ValueError,'order changed'):audit(root)
    def test_missing_projection_channel_fails_closed(self):
        import os
        from unittest.mock import patch
        from projection_tls import scope
        with patch.dict(os.environ,{},clear=True),self.assertRaisesRegex(ValueError,'Explicit mTLS projection channel'):
            scope()
    def test_checkpoint_source_upgrade_refuses_before_store_reopen(self):
        import hashlib
        from run_r06_first_window import verify_checkpoint_source
        value={'kind':'R06_ACTUAL_UTILITY_COMMIT_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(value)
        value['sourceManifestSHA256']='0'*64
        with self.assertRaisesRegex(ValueError,'frozen checkpoint source package'):
            verify_checkpoint_source(value)
    def good(self):
        return {'result':'PASS_STOP_INSPECT_NO_REPLAY','plantEventCount':0,'serviceStage':'PROVISIONED',
          **{k:True for k in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved']},
          **{k:False for k in ['intentExists','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']},
          'nativeColdAttempt':{'simulationInvoked':False,'simulationCallbacks':0}}
    def test_stopped_state_contract(self):self.assertEqual(validate_inspection(self.good())['serviceStage'],'PROVISIONED')
    def test_replay_authority_or_retirement_claim_refused(self):
        for key in ['commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission','automaticServiceRetirementPerformed','activeSourceTTLExpiryQualified']:
            value=self.good();value[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(value)
        value=self.good();value['plantEventCount']=1
        with self.assertRaises(ValueError):validate_inspection(value)

if __name__=='__main__':unittest.main()
