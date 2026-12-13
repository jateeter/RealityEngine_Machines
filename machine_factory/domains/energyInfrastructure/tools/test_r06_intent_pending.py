import copy,hashlib,tempfile,unittest
from pathlib import Path
import test_r06_action_pending as f03
from command_intent_store import CommandIntentStore,digest
from r06_order_audit import ROOT
from run_r06_action_pending import validate_checkpoint
from run_r06_first_window import validate_inspection,verify_checkpoint_source

class IntentPendingTests(unittest.TestCase):
    def checkpoint(self):
        v=f03.ActionPendingTests().checkpoint();event=v['service'][0]['events'][-1]
        command={'plantBindingSHA256':event['plantBindingSHA256'],'command':event['command']}
        v.update(kind='R06_INTENT_PENDING_CRASH_CHECKPOINT',phase='INTENT_PENDING_COMMITTED_BEFORE_ADAPTER_ENTRY',intentState='PENDING',intentCommand=command,
          intent={'commandSHA256':digest(command),'state':'PENDING','receiptSHA256':None},intentReserveCalls=1,commandGateConstructions=1,capabilityCalls=1,adapterCalls=0)
        return v
    def inspection(self):
        v=f03.ActionPendingTests().inspection();v.update(intentState='PENDING',intentReserved=True,intentReservationPreserved=True,intentReplayReservationRefused=True,intentReplacementRefused=True,intentReservationsPerformedByInspector=0);return v
    def test_exact_reserved_boundary(self):validate_checkpoint(self.checkpoint(),intent_pending=True);validate_inspection(self.inspection(),action_pending=True,intent_pending=True)
    def test_empty_acknowledged_or_effectful_boundary_refused(self):
        for key,value in [('intentState','EMPTY'),('intentReserveCalls',0),('commandGateConstructions',0),('capabilityCalls',0),('adapterCalls',1),('plantEventCount',1)]:
            v=self.checkpoint();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v,intent_pending=True)
        for key,value in [('state','ACKNOWLEDGED'),('receiptSHA256','receipt'),('commandSHA256','other')]:
            v=self.checkpoint();v['intent'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_checkpoint(v,intent_pending=True)
    def test_changed_command_binding_refused(self):
        v=self.checkpoint();v['intentCommand']['plantBindingSHA256']='other'
        with self.assertRaises(ValueError):validate_checkpoint(v,intent_pending=True)
    def test_reopen_consumed_slot_refuses_same_and_different_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'intent';scope='a'*64;command=self.checkpoint()['intentCommand']
            store=CommandIntentStore.create(root,scope);store.reserve(command);before=store.inspect()
            reopened=CommandIntentStore(root,scope)
            for candidate in [command,{'command':{'id':'other'}}]:
                with self.assertRaisesRegex(ValueError,'Command slot consumed'):reopened.reserve(candidate)
            self.assertEqual(reopened.inspect(),before);self.assertEqual(reopened.command(),command)
    def test_inspector_cannot_drop_reservation_or_restore_permission(self):
        for key,value in [('intentReservationPreserved',False),('intentReplayReservationRefused',False),('intentReplacementRefused',False),('intentReservationsPerformedByInspector',1),('intentReserved',False),('nativeLeaseRestored',True),('commandDispatched',True)]:
            v=self.inspection();v[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_inspection(v,action_pending=True,intent_pending=True)
    def test_prior_window_cannot_substitute(self):
        v={'kind':'R06_INTENT_PENDING_CRASH_CHECKPOINT','sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()}
        verify_checkpoint_source(v,action_pending=True,intent_pending=True)
        with self.assertRaises(ValueError):verify_checkpoint_source(v,action_pending=True)
        with self.assertRaises(ValueError):validate_checkpoint(self.checkpoint())
        with self.assertRaises(ValueError):validate_inspection(self.inspection(),action_pending=True)

if __name__=='__main__':unittest.main()
