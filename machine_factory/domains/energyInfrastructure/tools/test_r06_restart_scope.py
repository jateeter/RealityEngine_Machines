import copy,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from command_intent_store import CommandIntentStore
from run_r06_restart_scope import ORIGINS,origin_spec,reject_old_intent_binding,validate_identity_proof,validate_restart_result

class RestartScopeTests(unittest.TestCase):
    def proof(self,origin):
        spec=origin_spec(origin)
        return {'kind':'R06_FRESH_EXPLICIT_ENROLLMENT_SCOPE_PROOF','origin':origin,'pid':2,'deadOwnerPid':1,
          'oldEnrollmentSHA256':'a'*64,'freshEnrollmentSHA256':'b'*64,'oldWriterRevision':'c'*64,'freshWriterRevision':'d'*64,
          'oldEpochSHA256':'e'*64,'freshEpochSHA256':'f'*64,'oldSourceIdSHA256':'1'*64,'freshSourceIdSHA256':'2'*64,
          'oldSourceRegisteredAtCheckpoint':not spec['sourceRemoved'],'nativeScope':'FRESH_OWNER_CPP_CORE_ONLY',
          **{k:True for k in ['sameCertificatePin','freshSourceRegistered','explicitFreshEnrollmentActive','samePinnedSourceCode','oldIntentScopeBindingRefused']},
          **{k:False for k in ['freshSourceActive','freshCommandCapabilityMinted','oldCapabilityRestored','oldCommandDispatched','oldLeaseRestored','operationalAuthorizationIssued']},
          'nativeAfterScopeProbe':{'simulationInvoked':False,'simulationCallbacks':0}}
    def result(self,origin):
        spec=origin_spec(origin)
        return {'pid':2,'deadOwnerPid':1,'restartIdentityProof':self.proof(origin),'serviceStage':spec['service'],'intentState':spec['intent'],'plantEventCount':spec['events'],
          **{k:True for k in ['serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved','freshNegativeTestEnrollmentIssuedAndRevoked']},
          **{k:False for k in ['nativeLeaseRestored','commandCapabilityMinted','commandDispatched','automaticServiceRetirementPerformed','domainAdmission']}}
    def test_both_actual_origin_contracts(self):
        self.assertEqual(len(ORIGINS),2)
        for origin in ORIGINS:validate_identity_proof(self.proof(origin),origin);validate_restart_result(self.result(origin),origin)
    def test_reused_identity_or_process_refused(self):
        for origin in ORIGINS:
            for old,new in [('oldEnrollmentSHA256','freshEnrollmentSHA256'),('oldWriterRevision','freshWriterRevision'),('oldEpochSHA256','freshEpochSHA256'),('oldSourceIdSHA256','freshSourceIdSHA256'),('deadOwnerPid','pid')]:
                v=self.proof(origin);v[new]=v[old]
                with self.subTest(origin=origin,field=new),self.assertRaises(ValueError):validate_identity_proof(v,origin)
    def test_no_permission_or_capability_promotion(self):
        for key in ['freshSourceActive','freshCommandCapabilityMinted','oldCapabilityRestored','oldCommandDispatched','oldLeaseRestored','operationalAuthorizationIssued']:
            v=self.proof(next(iter(ORIGINS)));v[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):validate_identity_proof(v,v['origin'])
    def test_changed_code_or_certificate_cannot_confound_scope_test(self):
        for key in ['sameCertificatePin','samePinnedSourceCode','explicitFreshEnrollmentActive','oldIntentScopeBindingRefused']:
            v=self.proof(next(iter(ORIGINS)));v[key]=False
            with self.subTest(key=key),self.assertRaises(ValueError):validate_identity_proof(v,v['origin'])
    def test_actual_scope_constructor_refuses_before_token_mint(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=CommandIntentStore.create(Path(tmp)/'old','a'*64)
            core=SimpleNamespace(epoch='new',revision='b'*64,lease_ms=1000)
            grant=SimpleNamespace(epoch='new',lease_ms=1000,revision=lambda:'b'*64)
            with patch('scoped_simulation_command.secrets.token_hex',side_effect=AssertionError('No token may be minted')):
                self.assertTrue(reject_old_intent_binding(core,grant,ledger,'c'*64))
    def test_durable_origin_or_retirement_change_refused(self):
        for origin in ORIGINS:
            for key,value in [('plantEventCount',9),('serviceStage','RETIRED'),('nativeLeaseRestored',True),('negativeTestSourceRemoved',False)]:
                v=self.result(origin);v[key]=value
                with self.subTest(origin=origin,key=key),self.assertRaises(ValueError):validate_restart_result(v,origin)
    def test_callback_or_scope_escalation_refused(self):
        for label,mutate in [('callback',lambda v:v['nativeAfterScopeProbe'].update(simulationCallbacks=1)),('scope',lambda v:v.update(nativeScope='FIVE_VOTERS'))]:
            v=self.proof(next(iter(ORIGINS)));mutate(v)
            with self.subTest(label=label),self.assertRaises(ValueError):validate_identity_proof(v,v['origin'])
    def test_unknown_origin_refused(self):
        with self.assertRaises(ValueError):origin_spec('recovery-approved')

if __name__=='__main__':unittest.main()
