import copy,hashlib,tempfile,unittest
from pathlib import Path
from run_r06_authority_faults import CASES,VerifiedWorkerBuild,case_spec,validate_checkpoint,validate_inspection

class AuthorityFaultTests(unittest.TestCase):
    def checkpoint(self,case):
        spec=case_spec(case);command={'id':'cmd','expectedStateSHA256':'state','storagePowerKw':'-4'}
        receipt={'requestSHA256':'request','statement':{'stateSHA256':'state','journalSHA256':'journal','commandId':'cmd'}}
        event={'event':'GOVERNED_ACTION_PENDING','plantBindingSHA256':'plant','command':command,'utilityRequestSHA256':'request'}
        first={'registered':True,'sourceId':'source','source':{'active':True}};after=copy.deepcopy(first);after['source']['active']=spec['kind']!='EXPIRY'
        denial={'simulationInvoked':False,'controlAction':'DENY','simulationCallbacks':3,'reason':'SOURCE_OR_LEASE_INVALID' if spec['kind']=='EXPIRY' else 'OWNER_INVALID_AT_USE'}
        pending=spec['intent']=='PENDING';record={'plantBindingSHA256':'plant','command':command}
        from command_intent_store import digest
        audit=[{'event':name} for name in spec['audit']]
        if audit:audit[0]['beforeJournalSHA256']='journal';audit[1]['transactionReadbackMatched']=True
        return {'kind':'R06_AUTHORITY_FAULT_CRASH_CHECKPOINT','faultCase':case,'fault':{'kind':spec['kind'],'boundary':spec['boundary'],'firstSource':first,'sourceAfterFault':after,
          'ownerGrantActiveAfterFault':spec['kind']=='EXPIRY','ownerGrantWallLifetimeStillValid':True,'attempts':[copy.deepcopy(denial),copy.deepcopy(denial)],'nativeScope':'OWNER_CPP_CORE_ONLY','isolatedTTLOrNativeLeaseCausationQualified':False,'commandDeadlineExpired':case=='expire-before-commit'},
          'error':spec['error'],'plantEventCount':0,'stateSHA256':'state','expectedStateSHA256':'state','journalSHA256':'journal','expectedJournalSHA256':'journal',
          'writerRevision':'owner','service':[{'stage':spec['stage'],'scope':'owner','events':[{'event':'NATIVE_SOURCE_PROVISIONED'}]+([event] if pending else [])}],
          'utility':{'nextStep':1,'lastReceipt':receipt},'intentState':spec['intent'],'intent':{'commandSHA256':digest(record),'state':'PENDING','receiptSHA256':None} if pending else None,
          'intentCommand':record if pending else None,'adapterCalls':1 if pending else 0,'gatewayReuseRefused':pending,'transactionAudit':audit}
    def inspection(self,case):
        spec=case_spec(case);pending=spec['intent']=='PENDING'
        return {'result':'PASS_STOP_INSPECT_NO_REPLAY','faultCase':case,'plantEventCount':0,'serviceStage':spec['stage'],'intentState':spec['intent'],
          **{k:True for k in ['serviceScopeStillBlocked','utilityConsumedPreserved','utilityReplayRefused','oldWriterRegrantRefused','negativeTestSourceRemoved']},
          **{k:False for k in ['commandDispatched','capabilityRestored','intentOrServiceAckWritten','serviceRetired','domainAdmission']},
          'reservationProbesPerformed':pending,'reservationRewriteRefused':pending,'nativeColdAttempt':{'simulationInvoked':False,'simulationCallbacks':0}}
    def test_four_distinct_faults(self):
        self.assertEqual(len(CASES),4)
        for case in CASES:validate_checkpoint(self.checkpoint(case),case);validate_inspection(self.inspection(case),case)
    def test_live_boundary_or_specific_native_denial_required(self):
        for case in CASES:
            for label,mutate in [('not-live',lambda v:v['fault']['firstSource']['source'].update(active=False)),('invoked',lambda v:v['fault']['attempts'][0].update(simulationInvoked=True)),('grew',lambda v:v['fault']['attempts'][1].update(simulationCallbacks=4)),('wrong-owner',lambda v:v['fault'].update(ownerGrantActiveAfterFault=v['fault']['kind']!='EXPIRY'))]:
                v=self.checkpoint(case);mutate(v)
                with self.subTest(case=case,label=label),self.assertRaises(ValueError):validate_checkpoint(v,case)
    def test_speculative_commit_must_roll_back(self):
        case='expire-before-commit';v=self.checkpoint(case);v['transactionAudit'][-1]['event']='COMMITTED'
        with self.assertRaises(ValueError):validate_checkpoint(v,case)
        v=self.checkpoint(case);v['fault']['commandDeadlineExpired']=False
        with self.assertRaises(ValueError):validate_checkpoint(v,case)
        v=self.checkpoint(case);v['plantEventCount']=1
        with self.assertRaises(ValueError):validate_checkpoint(v,case)
    def test_revoke_before_fence_cannot_claim_mid_fence_cut(self):
        case='revoke-before-commit-fence';v=self.checkpoint(case);v['fault']['boundary']='INSIDE_COMMIT'
        with self.assertRaises(ValueError):validate_checkpoint(v,case)
    def test_intent_or_gateway_mismatch_refused(self):
        for case in CASES:
            v=self.checkpoint(case);v['gatewayReuseRefused']=not v['gatewayReuseRefused']
            with self.subTest(case=case),self.assertRaises(ValueError):validate_checkpoint(v,case)
    def test_inspection_cannot_promote_or_reserve_empty_slot(self):
        for case in CASES:
            for key in ['commandDispatched','capabilityRestored','intentOrServiceAckWritten','serviceRetired','domainAdmission']:
                v=self.inspection(case);v[key]=True
                with self.subTest(case=case,key=key),self.assertRaises(ValueError):validate_inspection(v,case)
        case='expire-before-begin';v=self.inspection(case);v['reservationProbesPerformed']=True
        with self.assertRaises(ValueError):validate_inspection(v,case)
    def test_real_authority_fence_does_not_acknowledge_mid_fence_revocation(self):
        import sqlite3,uuid
        from writer_authority import WriterAuthority
        with tempfile.TemporaryDirectory() as tmp:
            store=WriterAuthority.create_test_only(Path(tmp)/'authority')
            scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'fault.1','sourcePins':{'tools/test.py':'c'*64}}
            identity=store.enroll_test_only(scope)
            with store.execution_fence(identity,scope):
                with self.assertRaises(sqlite3.OperationalError):store.revoke(identity)
                self.assertTrue(store.is_active(identity,scope))
            store.revoke(identity);self.assertFalse(store.is_active(identity,scope))
    def test_revoked_inspection_uses_authority_store_not_active_scoped_ingress(self):
        import uuid
        from types import SimpleNamespace
        from writer_authority import WriterAuthority
        from run_r06_authority_faults import verify_revoked_authority
        with tempfile.TemporaryDirectory() as tmp:
            store=WriterAuthority.create_test_only(Path(tmp)/'authority')
            scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'inspect.1','sourcePins':{'tools/test.py':'c'*64}}
            identity=store.enroll_test_only(scope);boot=SimpleNamespace(authority_directory=store.path.parent,authority_id=store.authority_id)
            saved={'authorityId':store.authority_id,'enrollmentId':identity,'scope':scope}
            with self.assertRaises(ValueError):verify_revoked_authority(boot,saved)
            store.revoke(identity);verify_revoked_authority(boot,saved)
    def test_unknown_case_refused(self):
        with self.assertRaises(ValueError):case_spec('accept-all')
    def test_task_build_inventory_detects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'worker';p.write_bytes(b'original');cache=VerifiedWorkerBuild();cache.directory=root;cache.files=cache.inventory(root);cache.verify()
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):cache.verify()

if __name__=='__main__':unittest.main()
