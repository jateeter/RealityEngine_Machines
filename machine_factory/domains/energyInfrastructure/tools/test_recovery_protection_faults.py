"""Actual signed source/relay/SQL negatives; native evidence is a separate run."""
from copy import deepcopy
import hashlib,tempfile,unittest
from pathlib import Path
from durable_storage import ROOT,DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from recovery_protection_faults import CASES,ERRORS,Fault
from scoped_simulation_command import prepare_protection_recovery
from shared_plant_stream import CommittedPlantSnapshot
from signed_protection_source import SignedProtectionSource
from test_signed_protection_source import SensorKeyFixture

class RecoveryProtectionTests(SensorKeyFixture,unittest.TestCase):
    def run_fault(self,case):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);profile=ROOT/'assets/storage-device-opening-profile.json'
            plant=DurableStorageStore.create(root/'plant','protection.recovery.component',{
                'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json',
                'profileSHA256':hashlib.sha256(profile.read_bytes()).hexdigest()})
            plant.step({'id':'scoped-recovery-charge','storagePowerKw':'-1','expectedStateSHA256':plant.state_token()['expectedStateSHA256']})
            before=plant.export();state=plant.state_token()['expectedStateSHA256'];binding=plant_binding(plant)
            snapshot=CommittedPlantSnapshot.capture(plant,expected_journal_sha256=journal_sha(before),expected_state_sha256=state)
            source=SignedProtectionSource.create(root/'source',self.pin,binding,'component.protection');fault=Fault(case);counter=[0]
            def supplier():
                counter[0]+=1
                statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE','plantBindingSHA256':binding,
                    'epoch':'component.protection','sequence':counter[0],
                    'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],
                    'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':10,'sample':snapshot.protection_sample(10000)}
                evidence=fault.produce(statement,self.key);wire=deepcopy(evidence)
                fault.verify_diagnostic(snapshot,wire);self.assertEqual(wire,evidence)
                return wire
            relay=DurableProtection.create(root/'relay',binding)
            adapter=PreparedProtectedStorageAdapter(plant,relay,source.provider(supplier,self.certificate,lambda:10000),lambda:10000)
            prepared=prepare_protection_recovery(adapter,state,journal_sha(before),case);adapter.prepare(prepared.command())
            with self.assertRaisesRegex(ValueError,ERRORS[case]):adapter.execute(prepared.command(),lambda:True)
            self.assertEqual(plant.export(),before);self.assertEqual(counter[0],2)
            self.assertEqual([e['event'] for e in adapter.transaction_audit],['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK'])
            self.assertTrue(adapter.transaction_audit[1]['transactionReadbackMatched'])
            reopened=SignedProtectionSource(root/'source',self.pin,binding,'component.protection')
            self.assertEqual(reopened.inspect()['sequence'],2 if case in CASES[3:] else 1)
            persisted=DurableProtection(root/'relay',binding).snapshot()
            self.assertEqual(persisted['tripLatched'],case==CASES[-1]);self.assertEqual(persisted['position'],'OPEN' if case==CASES[-1] else 'CLOSED')
            with self.assertRaisesRegex(ValueError,'Fresh prepared adapter'):adapter.execute(prepared.command(),lambda:True)
            self.assertEqual(plant.export(),before)
            if case==CASES[3]:self.assertIn('SENSOR_STATE_BINDING_MISMATCH',adapter.protection_results[-1]['reasons'])
            if case==CASES[-1]:
                self.assertEqual(persisted['tripReasons'],['FREQUENCY_OUT_OF_RANGE'])
                healthy=snapshot.protection_sample(10001)
                self.assertFalse(DurableProtection(root/'relay',binding).evaluate(healthy,prepared.command(),10001)['allowSimulatedDispatch'])
                self.assertEqual(plant.export(),before)

    def test_tampered_signature_rolls_back_candidate_without_consuming_source_sequence(self):self.run_fault(CASES[0])
    def test_exact_signed_replay_rolls_back_candidate(self):self.run_fault(CASES[1])
    def test_stale_signed_timestamp_rolls_back_candidate(self):self.run_fault(CASES[2])
    def test_wrong_signed_state_reaches_independent_relay_and_rolls_back(self):self.run_fault(CASES[3])
    def test_late_signed_frequency_trip_persists_open_across_reopen(self):self.run_fault(CASES[4])
    def test_origin_namespace_prevents_certificate_epoch_reactivation(self):
        from authenticated_observation_ingress import source_pins
        from continuation_refusals import CASES as origins,refusal_epoch
        from writer_authority import WriterAuthority
        import uuid
        with tempfile.TemporaryDirectory() as td:
            authority=WriterAuthority.create_test_only(Path(td)/'authority')
            scope={'inboxId':str(uuid.uuid4()),'configurationSHA256':'b'*64,'certificateSHA256':self.pin,
                'epoch':refusal_epoch(origins[0],'continuation'),'sourcePins':dict(source_pins())}
            first=authority.enroll_test_only(scope);authority.revoke(first)
            with self.assertRaisesRegex(ValueError,'Writer epoch already enrolled'):
                authority.enroll_test_only({**scope,'inboxId':str(uuid.uuid4())})
            fresh={**scope,'inboxId':str(uuid.uuid4()),'epoch':refusal_epoch(origins[0],'protection')}
            identity=authority.enroll_test_only(fresh)
            self.assertTrue(authority.is_active(identity,fresh));self.assertFalse(authority.is_active(first,scope))

    def test_unknown_fault_cannot_create_fixture(self):
        for case in ('',None,'arbitrary-command'):
            with self.assertRaises(ValueError):Fault(case)

if __name__=='__main__':unittest.main()
