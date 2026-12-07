import json
import unittest
from specialist_behaviors import SpecialistSession,validate_live_binding

class Specialists(unittest.TestCase):
    def session(self,role='dispatch-planner'):
        return SpecialistSession(role,'bound-agent',{'allowedAssets':{'battery':{'minimumKw':'-4','maximumKw':'4'}},'evidenceRefs':['native-read-1']},clock_ms=lambda:100)
    def reply(self,s,result=None):
        return json.dumps({'taskId':s.task['taskId'],'evidenceSHA256':s.task['evidenceSHA256'],
            'result':result or {'assetId':'battery','operation':'dispatch_kw','value':'3','unit':'kW'}})
    def test_proposal_has_no_authority(self):
        s=self.session();r=s.accept(self.reply(s),'bound-agent');self.assertFalse(r['actuationAuthorized']);self.assertFalse(r['completionVerified'])
        with self.assertRaises(ValueError):s.accept(self.reply(s),'bound-agent')
    def test_other_peer_and_wrong_evidence(self):
        for peer,wrong in [('foreign',False),('bound-agent',True)]:
            s=self.session();raw=json.loads(self.reply(s))
            if wrong:raw['evidenceSHA256']='0'*64
            with self.assertRaises(ValueError):s.accept(json.dumps(raw),peer)
    def test_scope_and_self_approval_rejected(self):
        for changes in ({'approved':True},{'assetId':'foreign'},{'value':'5'},{'value':'NaN'},{'value':3},{'unit':'W'},{'operation':'shell'}):
            s=self.session();v=json.loads(self.reply(s));v['result'].update(changes)
            with self.assertRaises(ValueError):s.accept(json.dumps(v),'bound-agent')
    def test_expiry_and_clock_rollback(self):
        for now in (99,120100):
            s=self.session();s.clock=lambda:now
            with self.assertRaises(ValueError):s.accept(self.reply(s),'bound-agent')
    def test_malformed_is_consumed(self):
        for raw in ('{}','```json\n{}\n```','{"taskId":"a","taskId":"b"}','['*2000):
            s=self.session()
            with self.assertRaises((ValueError,json.JSONDecodeError)):s.accept(raw,'bound-agent')
            self.assertTrue(s.consumed)
    def test_analysis_and_assurance_cite_actual_evidence(self):
        for role in ('operations-analyst','assurance-analyst'):
            s=self.session(role);r=s.accept(self.reply(s,{'summary':'Observed native evidence.','evidenceRefs':['native-read-1']}),'bound-agent');self.assertFalse(r['completionVerified'])
            s=self.session(role)
            with self.assertRaises(ValueError):s.accept(self.reply(s,{'summary':'Unsupported.','evidenceRefs':['invented']}),'bound-agent')
    def test_binding_requires_pins(self):
        b={'role':'dispatch-planner','principal':'agent','capabilitySHA256':'1'*64,'adapter':'LOCAL_OPENCLAW','endpointIdentitySHA256':'2'*64}
        self.assertEqual(validate_live_binding(b),b)
        b['endpointIdentitySHA256']=''
        with self.assertRaises(ValueError):validate_live_binding(b)

if __name__=='__main__':unittest.main()
