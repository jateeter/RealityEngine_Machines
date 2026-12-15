"""Real local transactions/signatures/processes; native Source events are fixtures."""
from copy import deepcopy
from contextlib import closing
from pathlib import Path
import base64,hashlib,json,os,shutil,sqlite3,subprocess,sys,tempfile,time,unittest,uuid
from unittest.mock import patch
from ac01_dispatch import load_scenario
from ac01_electrical import initialization
from ac01_utility_source import UtilityRequestSource,statement
from authenticated_observation_ingress import source_pins
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_storage import ROOT,DurableStorageStore
from fenced_storage_adapter import plant_binding,FencedStorageAdapter
from nominal_reconciliation import NominalTarget,prepare,reconcile,inspect_reconciliation,PROFILE,DECISION
from operating_service import create,inspect,contract
from process_reconciliation import revision,journal_sha
from run_r06_first_window import write
from simulator_evidence import sign,command
from specialist_behaviors import canonical,digest
from test_signed_protection_source import SensorKeyFixture
from writer_authority import WriterAuthority


class NominalFixture(SensorKeyFixture):
    @classmethod
    def setUpClass(cls):
        SensorKeyFixture.setUpClass.__func__(cls);cls.openssl=shutil.which('openssl');base=Path(cls.material.name)
        cls.review_key=base/'review.key';cls.review_public=base/'review.pem'
        command(['genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(cls.review_key)])
        command(['pkey','-in',str(cls.review_key),'-pubout','-out',str(cls.review_public)])
    def make(self,origin='pending',*,leave_worker=False,revoke=True,legacy_fault=False):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.owner=self.root/'owner';self.owner.mkdir(mode=0o700)
        self.plant=DurableStorageStore.create(self.root/'plant','ac01.native.utility',initialization());self.binding=plant_binding(self.plant)
        self.authority=WriterAuthority.create_test_only(self.root/'authority');boot=self.root/'bootstrap';bootsha=AuthorityBootstrap.provision_test_only(boot,self.authority)
        scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'a'*64,'certificateSHA256':self.pin,'epoch':'ac01.dispatch.0','sourcePins':dict(source_pins())}
        enrollment=self.authority.enroll_test_only(scope);self.scope=revision(scope,enrollment,self.authority.authority_id)
        self.utility=UtilityRequestSource.create(self.root/'utility',self.pin,self.binding);opening=self.plant.export();state=self.plant.state_token()['expectedStateSHA256']
        body=statement(self.binding,state,journal_sha(opening),0,int(time.time()*1000));evidence=sign(body,self.key)
        consumed=origin!='pre-intake'
        if consumed:self.utility.consume(evidence,self.certificate,state,journal_sha(opening),0,body['issuedAtMs'])
        service=self.root/'service';create(service,self.binding)
        source={'sourceId':contract()[0]['nativeSourcePrefix']+self.scope[:12],'registered':True,'source':{'active':False}}
        events=[{'event':'NATIVE_SOURCE_PROVISIONED','readback':source}];stage='PROVISIONED';record=None
        has_intent=origin not in ['pre-intake','consumed']
        if has_intent:
            self.ledger=CommandIntentStore.create(self.owner/'intent',self.scope)
            self.cmd={'id':body['commandId'],'storagePowerKw':body['storagePowerKw'],'expectedStateSHA256':state}
            record={'plantBindingSHA256':self.binding,'command':self.cmd}
            if origin!='before-begin':
                stage='ACTION_PENDING';events.append({'event':'GOVERNED_ACTION_PENDING','actionId':contract()[0]['actionId'],'source':{**source,'source':{'active':True}},'command':self.cmd,'utilityRequestSHA256':self.utility.inspect()['lastReceipt']['requestSHA256'],'plantBindingSHA256':self.binding})
            if origin not in ['empty','before-begin']:self.ledger.reserve(record)
            if origin in ['committed','intent-ack','service-ack']:
                response=FencedStorageAdapter(self.plant).execute(self.cmd,lambda:True)
                if origin!='committed':self.ledger.acknowledge(record,response)
                if origin=='service-ack':
                    stage='ACKNOWLEDGED';events.append({'event':'ACTUAL_ACTION_ACKNOWLEDGED','intent':self.ledger.inspect(),'journalHeadSHA256':self.plant.export()['headSHA256'],'observation':self.plant.observe()})
        with closing(sqlite3.connect(service/'simulation.sqlite3')) as db:db.execute('INSERT INTO service VALUES(?,?,?,?)',(self.scope,contract()[1],stage,json.dumps(events)));db.commit()
        saved={'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),'scope':scope,'workerPids':{},'pid':0,'writerRevision':self.scope,'nativeSource':source,'service':inspect(service),'authorityId':self.authority.authority_id,'enrollmentId':enrollment,'intentExists':has_intent,'journalSHA256':journal_sha(self.plant.export()),'utility':self.utility.inspect()}
        if legacy_fault:
            saved.update(kind='R06_AUTHORITY_FAULT_CRASH_CHECKPOINT',intentState='EMPTY' if self.ledger.inspect() is None else self.ledger.inspect()['state'],intent=self.ledger.inspect(),intentCommand=self.ledger.command());saved.pop('intentExists')
        req={'directory':str(self.owner),'plantDirectory':str(self.root/'plant'),'runId':self.plant.run_id,'ac01OperatingServiceDirectory':str(service),'ac01UtilityDirectory':str(self.root/'utility'),'ac01UtilitySignerSHA256':self.pin,'ac01UtilityCertificate':self.certificate,'ac01UtilityEvidence':evidence,'bootstrapPath':str(boot),'bootstrapSHA256':bootsha,'authorityDirectory':str(self.root/'authority'),'stateSHA256':state,'journalSHA256':journal_sha(opening),'ac01Step':0,'ac01ScenarioSHA256':load_scenario()[1],'ac01ElectricalCoupling':True,'ac01DynamicRamp':True,'ac01OperatingService':True}
        self.workers=[subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']) for _ in range(4)]
        self.addCleanup(self.stop_workers,self.workers)
        saved['workerPids']=dict(zip(['lsp','scala','rust','go'],[p.pid for p in self.workers]));write(self.root/'unstamped.json',saved);write(self.root/'request.json',req)
        code="from run_r06_first_window import load,write; from nominal_reconciliation import stamp_original_checkpoint; import os,sys; v=load(sys.argv[1]); v['pid']=os.getpid(); write(sys.argv[2],stamp_original_checkpoint(v)); os._exit(89)"
        p=subprocess.run([sys.executable,'-c',code,str(self.root/'unstamped.json'),str(self.root/'checkpoint.json')],env={**os.environ,'PYTHONPATH':str(ROOT/'tools')});self.assertEqual(p.returncode,89)
        if not leave_worker:self.stop_workers()
        if revoke:self.authority.revoke(enrollment)
        self.target=NominalTarget.from_checkpoint(self.root/'request.json',self.root/'checkpoint.json')
        self.policy={'kind':'TEST_ONLY_NOMINAL_RECONCILIATION_REVIEW_POLICY','reviewers':{'fixture.owner':{'enabled':True,'scope':PROFILE,'publicKeyFile':str(self.review_public),'publicKeyFileSHA256':hashlib.sha256(self.review_public.read_bytes()).hexdigest()}}}
        return self.target
    def stop_workers(self,workers=None):
        for p in (getattr(self,'workers',[]) if workers is None else workers):
            if p.poll() is None:p.terminate()
            p.wait(timeout=10)
    def approve(self,proposal,**changes):
        at=int(time.time()*1000);body={'kind':'TEST_ONLY_ACCOUNTABLE_NOMINAL_DISPOSITION','decisionId':str(uuid.uuid4()),'reviewerPrincipal':'fixture.owner','proposalSHA256':digest(proposal),'decision':DECISION,'rationale':'Synthetic nominal retirement qualification, without replay','competenceStatement':'Fixture software-engineering test actor','conflictStatement':'Fixture author, not independent review','issuedAtMs':max(proposal['issuedAtMs'],at),'expiresAtMs':proposal['expiresAtMs'],**changes}
        sig=subprocess.run([self.openssl,'dgst','-sha384','-sign',str(self.review_key)],input=canonical(body),capture_output=True,check=True).stdout
        return {'payload':body,'signature':base64.b64encode(sig).decode()}
    def bytes(self):return {str(p):p.read_bytes() for p in self.root.rglob('*.sqlite3') if p.parent.name!='service'}


class ReconciliationApiTests(NominalFixture,unittest.TestCase):
    def test_all_nominal_durable_boundaries_retire_without_replay_or_ack_fabrication(self):
        for origin in ['pre-intake','consumed','before-begin','empty','pending','committed','intent-ack','service-ack']:
            with self.subTest(origin=origin):
                self.make(origin);before=self.bytes();proposal=prepare(self.target);decision=self.approve(proposal)
                r=reconcile(self.target,proposal,decision,self.policy,openssl=self.openssl)
                self.assertEqual(self.bytes(),before);self.assertEqual(inspect(self.root/'service')[0]['stage'],'RETIRED');self.assertEqual(inspect_reconciliation(self.target),r['receipt'])
                for key in ['commandRetried','ackWritten','plantModified','intentModified','utilityModified','oldAuthorityRestored','newOperatingScopeAuthorized','domainAdmission']:self.assertIs(r['receipt'][key],False)
    def test_legacy_fault_schema_still_requires_original_intent_store(self):
        self.make('before-begin',legacy_fault=True);p=prepare(self.target);d=self.approve(p)
        result=reconcile(self.target,p,d,self.policy,openssl=self.openssl);self.assertEqual(result['receipt']['outcome'],'ABORTED_NO_LOCAL_COMMIT')
        self.make('before-begin',legacy_fault=True);(self.owner/'intent').rename(self.owner/'missing-intent')
        with self.assertRaises(ValueError):prepare(self.target)
    def test_unknown_or_wrong_key_approval_never_changes_service(self):
        self.make();p=prepare(self.target);d=self.approve(p);before=(self.root/'service/simulation.sqlite3').read_bytes()
        for policy in [{'kind':self.policy['kind'],'reviewers':{}},{**self.policy,'reviewers':{'fixture.owner':{**self.policy['reviewers']['fixture.owner'],'publicKeyFileSHA256':'f'*64}}}]:
            with self.assertRaises(ValueError):reconcile(self.target,p,d,policy,openssl=self.openssl)
            self.assertEqual(before,(self.root/'service/simulation.sqlite3').read_bytes())
    def test_tampered_or_different_proposal_signature_refuses(self):
        self.make();p=prepare(self.target);d=self.approve(p);d['payload']['rationale']='tampered'
        with self.assertRaises(ValueError):reconcile(self.target,p,d,self.policy,openssl=self.openssl)
        self.assertEqual(inspect(self.root/'service')[0]['stage'],'ACTION_PENDING')
    def test_duplicate_is_idempotent_and_conflicting_decision_refuses(self):
        self.make('committed');p=prepare(self.target);d=self.approve(p);a=reconcile(self.target,p,d,self.policy,openssl=self.openssl);raw=(self.root/'service/simulation.sqlite3').read_bytes()
        b=reconcile(self.target,p,d,self.policy,openssl=self.openssl);self.assertTrue(b['idempotentReplay']);self.assertEqual(a['receipt'],b['receipt']);self.assertEqual(raw,(self.root/'service/simulation.sqlite3').read_bytes())
        with self.assertRaises(ValueError):reconcile(self.target,p,self.approve(p),self.policy,openssl=self.openssl)
    def test_stale_plant_or_utility_evidence_refuses(self):
        self.make();p=prepare(self.target);d=self.approve(p);self.plant.advance_evaluation_clock(1)
        with self.assertRaises(ValueError):reconcile(self.target,p,d,self.policy,openssl=self.openssl)
        self.assertEqual(inspect(self.root/'service')[0]['stage'],'ACTION_PENDING')
    def test_expired_decision_and_proposal_refuse(self):
        self.make();p=prepare(self.target);d=self.approve(p)
        with self.assertRaises(ValueError):reconcile(self.target,p,d,self.policy,openssl=self.openssl,now_ms=p['expiresAtMs'])
    def test_live_original_worker_blocks_proposal(self):
        self.make(leave_worker=True)
        with self.assertRaisesRegex(ValueError,'processes'):prepare(self.target)
    def test_unrevoked_scope_blocks_proposal(self):
        self.make(revoke=False)
        with self.assertRaisesRegex(ValueError,'revocation'):prepare(self.target)
    def test_missing_intent_cannot_become_abort(self):
        self.make();(self.owner/'intent').rename(self.owner/'parked-intent')
        with self.assertRaises(ValueError):prepare(self.target)
    def test_changed_target_or_host_boundary_refuses(self):
        self.make();path=self.root/'checkpoint.json';v=json.loads(path.read_text());v['nominalProcessBoundary']['hostBootSHA256']='f'*64;path.write_text(json.dumps(v))
        with self.assertRaises(ValueError):prepare(self.target)
    def test_expired_signed_approval_with_live_proposal_refuses(self):
        self.make();p=prepare(self.target);d=self.approve(p,issuedAtMs=p['issuedAtMs'],expiresAtMs=p['issuedAtMs']+1)
        with self.assertRaises(ValueError):reconcile(self.target,p,d,self.policy,openssl=self.openssl,now_ms=p['issuedAtMs']+2)
    def test_changed_utility_cursor_refuses_stale_approval(self):
        self.make();p=prepare(self.target);d=self.approve(p)
        with closing(sqlite3.connect(self.utility.path)) as db:db.execute('UPDATE utility SET next_step=2');db.commit()
        with self.assertRaises(ValueError):reconcile(self.target,p,d,self.policy,openssl=self.openssl)
        self.assertEqual(inspect(self.root/'service')[0]['stage'],'ACTION_PENDING')
    def test_evidence_writer_cannot_commit_during_service_disposition(self):
        self.make();p=prepare(self.target);d=self.approve(p);seen=[]
        def checkpoint(phase):
            if phase=='after_evidence':
                with closing(sqlite3.connect(self.utility.path,timeout=0)) as db:
                    db.execute('UPDATE utility SET next_step=2')
                    with self.assertRaises(sqlite3.OperationalError):db.commit()
                    db.rollback();seen.append(True)
        with patch('nominal_reconciliation._checkpoint',side_effect=checkpoint):reconcile(self.target,p,d,self.policy,openssl=self.openssl)
        self.assertEqual(seen,[True]);self.assertEqual(self.utility.inspect()['nextStep'],1)
    def test_retirement_never_reopens_old_intent_or_enrollment(self):
        self.make();p=prepare(self.target);reconcile(self.target,p,self.approve(p),self.policy,openssl=self.openssl)
        with self.assertRaises(ValueError):self.ledger.reserve({'plantBindingSHA256':self.binding,'command':self.cmd})
        saved=json.loads((self.root/'checkpoint.json').read_text())
        with self.assertRaises(ValueError):self.authority.authorize_scope(saved['scope'])
    def test_corrupt_audit_cannot_report_success(self):
        self.make();p=prepare(self.target);reconcile(self.target,p,self.approve(p),self.policy,openssl=self.openssl)
        with closing(sqlite3.connect(self.root/'service/simulation.sqlite3')) as db:db.execute("UPDATE nominal_reconciliation SET receipt_sha=?",('f'*64,));db.commit()
        with self.assertRaises(ValueError):inspect_reconciliation(self.target)
    def test_two_concurrent_callers_cannot_append_two_dispositions(self):
        self.make();p=prepare(self.target);d=self.approve(p)
        for name,value in [('proposal',p),('decision',d),('policy',self.policy)]:write(self.root/(name+'.json'),value)
        code="""import nominal_reconciliation as n,json,sqlite3,sys
from pathlib import Path
r=Path(sys.argv[1])
t=n.NominalTarget.from_checkpoint(r/'request.json',r/'checkpoint.json')
try:
 n.reconcile(t,json.loads((r/'proposal.json').read_text()),json.loads((r/'decision.json').read_text()),json.loads((r/'policy.json').read_text()),openssl=sys.argv[2])
except sqlite3.OperationalError:
 sys.exit(4)
"""
        children=[subprocess.Popen([sys.executable,'-c',code,str(self.root),self.openssl],env={**os.environ,'PYTHONPATH':str(ROOT/'tools')}) for _ in range(2)]
        codes=[c.wait(timeout=60) for c in children];self.assertIn(0,codes);self.assertTrue(all(c in [0,4] for c in codes))
        with closing(sqlite3.connect(self.root/'service/simulation.sqlite3')) as db:self.assertEqual(db.execute('SELECT count(*) FROM nominal_reconciliation').fetchone()[0],1)
        self.assertEqual(len(inspect(self.root/'service')[0]['events']),3)
    def test_audit_and_service_commit_are_atomic_across_abrupt_exit(self):
        for phase in ['after_decision','after_evidence','after_audit_insert','after_service_update','before_commit','after_commit']:
            with self.subTest(phase=phase):
                self.make('committed');p=prepare(self.target);d=self.approve(p);before=self.bytes()
                for name,value in [('proposal',p),('decision',d),('policy',self.policy)]:write(self.root/(name+'.json'),value)
                code="import nominal_reconciliation as n,json,os,sys; from pathlib import Path; r=Path(sys.argv[1]); t=n.NominalTarget.from_checkpoint(r/'request.json',r/'checkpoint.json'); n._checkpoint=lambda phase:os._exit(77) if phase==sys.argv[2] else None; n.reconcile(t,json.loads((r/'proposal.json').read_text()),json.loads((r/'decision.json').read_text()),json.loads((r/'policy.json').read_text()),openssl=sys.argv[3])"
                child=subprocess.run([sys.executable,'-c',code,str(self.root),phase,self.openssl],env={**os.environ,'PYTHONPATH':str(ROOT/'tools')});self.assertEqual(child.returncode,77)
                stored=inspect_reconciliation(self.target);self.assertEqual(self.bytes(),before)
                if phase=='after_commit':self.assertIsNotNone(stored);self.assertEqual(inspect(self.root/'service')[0]['stage'],'RETIRED')
                else:
                    self.assertIsNone(stored);self.assertEqual(inspect(self.root/'service')[0]['stage'],'ACTION_PENDING')
                    result=reconcile(self.target,p,d,self.policy,openssl=self.openssl);self.assertEqual(result['receipt']['outcome'],'COMMITTED_ACK_MISSING_RETAINED')


if __name__=='__main__':unittest.main()
