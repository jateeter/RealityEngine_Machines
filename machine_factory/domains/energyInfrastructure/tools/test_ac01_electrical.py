"""Actual coupled store / signed protections; independent solver and isolation checks."""
from copy import deepcopy
from pathlib import Path
import json,math,tempfile,unittest
from ac01_electrical import initialization,verify_journal,expectations
from durable_storage import DurableStorageStore,encode
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from ac01_utility_source import UtilityRequestSource
import test_ac01_dynamic as dynamic_tests
from test_signed_protection_source import SensorKeyFixture
from command_intent_store import CommandIntentStore
from shared_plant_stream import CommittedPlantSnapshot
from process_reconciliation import journal_sha


class ElectricalTests(SensorKeyFixture,unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.store=DurableStorageStore.create(self.root/'plant','electrical.component',initialization())
        self.binding=plant_binding(self.store);self.relay=DurableProtection.create(self.root/'relay',self.binding)
        self.utility=UtilityRequestSource.create(self.root/'utility',self.pin,self.binding)

    def request(self,step):return {**dynamic_tests.DynamicTests.request(self,step),'ac01ElectricalCoupling':True}
    adapter=dynamic_tests.DynamicTests.adapter

    def run_five(self):
        for step in range(5):
            adapter,profile,_,snapshot=self.adapter(step)
            self.assertEqual(snapshot.body['electricalFieldOrigin'],'SIMULATED_ELECTRICAL_NETWORK_NOT_PHYSICAL')
            adapter.prepare(profile.command());result=adapter.execute(profile.command(),lambda:True)
            ledger=CommandIntentStore.create(self.root/('intent-'+str(step)),str(step)*64)
            record={'plantBindingSHA256':self.binding,'command':profile.command()}
            ledger.reserve(record);ledger.acknowledge(record,result)
            self.assertLessEqual(len(encode(result)),65536)
            self.store=DurableStorageStore(self.root/'plant','electrical.component')

    def test_signed_protected_coupled_transactions_ack_reopen_and_independent_solver(self):
        self.run_five();r=verify_journal(self.store.export())
        self.assertEqual(r['independentElectricalChecks'],1435)
        self.assertEqual(self.store.observe()['storedEnergyKWh'],'3.164250')
        self.assertGreater(r['totals']['importedKWh'],2.75196)
        self.assertNotIn('importedKWh',self.store.observe()['exactDynamicState'])

    def test_frequency_fault_drives_pcc_isolation_and_unknown_island_frequency(self):
        self.run_five()
        fault=self.store._operation('ELECTRICAL_FAULT',{'durationMs':100,'gridHz':61})['result']
        self.assertAlmostEqual(fault['observation']['electricalState']['frequencyHz'],61-math.exp(-2),places=10)
        state=self.store.state_token()['expectedStateSHA256'];snapshot=CommittedPlantSnapshot.capture(self.store,expected_journal_sha256=journal_sha(self.store.export()),expected_state_sha256=state)
        sample=snapshot.protection_sample(10000)
        self.assertEqual(sample['quality'],'GOOD');self.assertEqual(sample['frequencyHz'],'60.86')
        decision=self.relay.evaluate(sample,{'id':'trip-only','storagePowerKw':'0','expectedStateSHA256':state},10000)
        self.assertFalse(decision['allowSimulatedDispatch']);self.assertTrue(decision['tripLatched'])
        trip=self.store._operation('ELECTRICAL_TRIP',{'relaySnapshotSHA256':'a'*64,'stuckClosed':False})['result']
        at5=next(r for r in trip['readings'] if r['elapsedMs']==5)
        self.assertEqual(at5['pccPowerW'],0);self.assertEqual(at5['pccPosition'],'CLOSED')
        self.assertEqual(trip['final']['pccPosition'],'OPEN');self.assertEqual(trip['final']['criticalServedW'],0)
        journal=self.store.export();state=self.store.state_token()['expectedStateSHA256']
        after=CommittedPlantSnapshot.capture(self.store,expected_journal_sha256=journal_sha(journal),expected_state_sha256=state).protection_sample(10001)
        self.assertEqual(after['quality'],'UNKNOWN');self.assertIsNone(after['frequencyHz'])
        self.assertEqual(DurableStorageStore(self.root/'plant','electrical.component').export(),journal)

    def test_stuck_pcc_contact_is_distinct_from_series_isolation(self):
        self.run_five();self.store._operation('ELECTRICAL_FAULT',{'durationMs':100,'gridHz':61})
        trip=self.store._operation('ELECTRICAL_TRIP',{'relaySnapshotSHA256':'a'*64,'stuckClosed':True})['result']
        self.assertEqual(trip['final']['pccPosition'],'CLOSED');self.assertEqual(trip['final']['seriesPosition'],'OPEN')
        self.assertEqual(trip['final']['pccPowerW'],0)

    def test_false_meter_voltage_and_isolation_cannot_pass_electrical_oracle(self):
        self.run_five();good=self.store.export()
        for mutate in [lambda j:j['events'][1]['receipt']['electricalTrace']['samples'][4].update(phaseVoltageV=240),
                       lambda j:j['events'][1]['receipt']['electricalTrace']['samples'][4].update(importedKWh=0),
                       lambda j:j['events'][1]['receipt']['electricalTrace']['samples'][4].update(effectiveIsolation='OPEN')]:
            bad=deepcopy(good);mutate(bad)
            with self.assertRaises(ValueError):verify_journal(bad)


if __name__=='__main__':unittest.main()
