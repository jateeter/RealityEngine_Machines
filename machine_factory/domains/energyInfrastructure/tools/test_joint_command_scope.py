import json,unittest
from copy import deepcopy
from types import SimpleNamespace
from joint_command_scope import CROSS_SCOPE_CASE,remember,borrow,validate_cross_scope
from test_tls_native_worker import RESULT
class CrossScopeTests(unittest.TestCase):
    def objects(self):
        a={'token':'a'*64,'assetId':'fixture.battery-inverter','command':{'id':'prior'}}
        b={'token':'b'*64,'assetId':'fixture.battery-inverter','command':{'id':'target'}}
        return SimpleNamespace(capability=lambda:deepcopy(a)),SimpleNamespace(revision=lambda:'1'*64),SimpleNamespace(capability=lambda:deepcopy(b)),SimpleNamespace(revision=lambda:'2'*64)
    def test_prior_acknowledgement_scope_and_commitment_are_required(self):
        origin,first,target,second=self.objects()
        with self.assertRaises(ValueError):remember(origin,first,{'state':'PENDING'})
        prior=remember(origin,first,{'state':'ACKNOWLEDGED'});cap,evidence=borrow(prior,target,second)
        self.assertNotIn('a'*64,json.dumps(evidence));self.assertNotIn('b'*64,json.dumps(evidence))
        cap['command']['id']='mutated';self.assertEqual(prior['capability']['command']['id'],'prior')
        with self.assertRaises(ValueError):borrow(prior,target,first)
        prior['capability']['command']['id']='forged'
        with self.assertRaises(ValueError):borrow(prior,target,second)
    def fixture(self):
        origin,first,target,second=self.objects();prior=remember(origin,first,{'state':'ACKNOWLEDGED'});_,evidence=borrow(prior,target,second)
        healthy={'intent':'ACKNOWLEDGED','adapterCalls':1,'commandReplay':'REFUSED','qualification':{'delivery':{'grantRevision':'1'*64}},'writerRevision':prior['writerRevision'],'capabilitySHA256':prior['commitment']}
        outcome={'injection':evidence,'qualification':{'delivery':{'grantRevision':'2'*64}},'adapterCalls':0,'sensorReads':0,'intent':'NOT_RESERVED','intentSnapshot':None,'plantUnchanged':True,'fanoutRevoked':False,'durableOwnerActive':True,'capabilityReplay':'REFUSED','ownCapabilityAfterRefusal':'REFUSED'}
        methods=['attempt_simulation','deliver','attempt_simulation','deliver'];trace=[]
        for phase,method in enumerate(methods):
            result={**RESULT,'ingested':phase in (1,3),'simulationInvoked':phase in (1,3),'simulationCallbacks':[0,1,1,2][phase]}
            trace.extend({'nativeScopeSequence':2,'member':m,'method':method,'result':dict(result)} for m in ('cpp','lsp','scala','rust','go'))
        audit={CROSS_SCOPE_CASE:[{'method':method,'result':'AGREES','followersVote':False} for method in methods]}
        return {'cases':{'healthy':healthy,CROSS_SCOPE_CASE:outcome}},trace,audit
    def test_extra_native_use_wrong_origin_or_reserved_intent_cannot_pass(self):
        report,trace,audits=self.fixture();validate_cross_scope(report,trace,audits)
        changed=deepcopy(trace);changed.append({**changed[-1],'method':'attempt_simulation'})
        with self.assertRaises(ValueError):validate_cross_scope(report,changed,audits)
        for mutation in [lambda o:o.update(intentSnapshot={'state':'PENDING'}),lambda o:o['injection'].update(sourceCapabilitySHA256='f'*64),lambda o:o['injection'].update(targetWriterRevision='1'*64),lambda o:o.update(durableOwnerActive=False)]:
            changed=deepcopy(report);mutation(changed['cases'][CROSS_SCOPE_CASE])
            with self.assertRaises(ValueError):validate_cross_scope(changed,trace,audits)
if __name__=='__main__':unittest.main()
