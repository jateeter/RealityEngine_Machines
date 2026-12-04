import hashlib,json,os,tempfile,time,unittest
from copy import deepcopy
from pathlib import Path
from authenticated_observation_ingress import WriterGrant,source_pins
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_storage import ROOT,DurableStorageStore
from fenced_storage_adapter import plant_binding
from known_rollback_recovery import RECOVERY_COMMAND
from process_reconciliation import journal_sha,spawn_inspection
from writer_authority import WriterAuthority
class ProcessReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.directory=Path(temporary.name)
        authority=WriterAuthority.create_test_only(self.directory/'authority');boot=self.directory/'bootstrap.json';pin=AuthorityBootstrap.provision_test_only(boot,authority)
        grants=[]
        for number in (1,2):
            scope={'inboxId':f'00000000-0000-0000-0000-{number:012d}','configurationSHA256':'a'*64,'certificateSHA256':'b'*64,'epoch':'process.'+str(number),'sourcePins':dict(source_pins())}
            identity=authority.enroll_test_only(scope)
            grants.append(WriterGrant(scope['inboxId'],scope['configurationSHA256'],scope['certificateSHA256'],scope['epoch'],source_pins(),1000,time.monotonic()+60,authority,identity))
        authority.revoke(grants[0].enrollment_id)
        profile=ROOT/'assets/storage-device-opening-profile.json'
        self.plant=DurableStorageStore.create(self.directory/'plant','process.inspection',{'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
        state=self.plant.state_token()['expectedStateSHA256'];old=CommandIntentStore.create(self.directory/'old',grants[0].revision());new=CommandIntentStore.create(self.directory/'new',grants[1].revision())
        record={'plantBindingSHA256':plant_binding(self.plant),'command':{'id':'scoped-ramp-charge','storagePowerKw':'-1','expectedStateSHA256':state}};old.reserve(record)
        command={**record,'command':{**record['command'],'id':RECOVERY_COMMAND}};receipt=self.plant.step(command['command']);new.reserve(command);new.acknowledge(command,receipt)
        self.request={'bootstrapPath':str(boot),'bootstrapSHA256':pin,'authorityDirectory':str(authority.path.parent),'plantDirectory':str(self.plant.path.parent),'runId':self.plant.run_id,'journalSHA256':journal_sha(self.plant.export()),
            'old':{'enrollmentId':grants[0].enrollment_id,'writerRevision':grants[0].revision(),'ledgerDirectory':str(old.path.parent),'intent':old.inspect()},
            'new':{'enrollmentId':grants[1].enrollment_id,'writerRevision':grants[1].revision(),'ledgerDirectory':str(new.path.parent),'intent':new.inspect()}}
    def test_fresh_child_reconciles_without_restoring_permission(self):
        result=spawn_inspection(self.request)
        self.assertNotEqual(result['pid'],os.getpid());self.assertEqual(result['parentPid'],os.getpid())
        self.assertFalse(result['capabilityMinted']);self.assertFalse(result['nativeLeaseRestored']);self.assertEqual(result['committedEventCount'],1)
    def test_wrong_journal_or_bootstrap_pin_refused_without_plant_change(self):
        before=self.plant.export()
        for field in ['journalSHA256','bootstrapSHA256']:
            changed=deepcopy(self.request);changed[field]='0'*64
            with self.assertRaises(ValueError):spawn_inspection(changed)
        self.assertEqual(self.plant.export(),before)
    def test_wrong_writer_revision_cannot_reconcile(self):
        changed=deepcopy(self.request);changed['old']['writerRevision']='0'*64
        with self.assertRaises(ValueError):spawn_inspection(changed)
if __name__=='__main__':unittest.main()
