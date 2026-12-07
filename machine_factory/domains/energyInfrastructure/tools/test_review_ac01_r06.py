from copy import deepcopy
import json
import unittest
from review_ac01_r06 import ROOT, EVENTS, audit_record


class LifecycleAuditTests(unittest.TestCase):
    def setUp(self):
        self.profile=json.loads((ROOT/'assets/ac01-operating-service.json').read_text())
        scope='a'*64;identity=self.profile['nativeSourcePrefix']+scope[:12]
        def state(active):return {'registered':True,'sourceId':identity,'source':{'id':identity,'active':active,'ttlMs':1000,'region':self.profile['inputRegion']},'controlAction':'DENY','acceptedDomainSourceActivationPerformed':False}
        self.record={'scope':scope,'stage':'RETIRED','events':[{'event':EVENTS[0],'readback':state(False)},{'event':EVENTS[1],'source':state(True),'actionId':self.profile['actionId']},{'event':EVENTS[2],'intent':{'state':'ACKNOWLEDGED'}},{'event':EVENTS[3],'expired':state(False),'expiredNativeAttempt':{'simulationInvoked':False},'retired':{'registered':False,'sourceId':identity}}]}

    def test_structure_fixture_only_not_native_execution(self):
        self.assertEqual(audit_record(self.record,self.profile)['eventsChecked'],4)

    def test_incomplete_or_reordered_refused(self):
        for mutate in [lambda x:x.update(stage='ACTION_PENDING'),lambda x:x['events'].reverse()]:
            changed=deepcopy(self.record);mutate(changed)
            with self.assertRaises(ValueError):audit_record(changed,self.profile)

    def test_false_ack_expiry_retirement_or_scope_refused(self):
        changes=[lambda x:x['events'][2]['intent'].update(state='PENDING'),lambda x:x['events'][3]['expiredNativeAttempt'].update(simulationInvoked=True),lambda x:x['events'][3]['retired'].update(registered=True),lambda x:x['events'][1]['source'].update(sourceId='foreign'),lambda x:x['events'][0]['readback']['source'].update(ttlMs=2000)]
        for mutate in changes:
            changed=deepcopy(self.record);mutate(changed)
            with self.assertRaises(ValueError):audit_record(changed,self.profile)


if __name__=='__main__':unittest.main()
