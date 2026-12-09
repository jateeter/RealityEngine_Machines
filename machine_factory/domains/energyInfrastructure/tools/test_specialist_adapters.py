import json
import unittest
from specialist_behaviors import SpecialistSession,digest
from specialist_adapters import SpecialistAdapter

class Adapters(unittest.TestCase):
    def setup_case(self,adapter):
        self.session=SpecialistSession('dispatch-planner','agent',{'allowedAssets':{'battery':{'minimumKw':'-4','maximumKw':'4'}}})
        self.binding={'role':'dispatch-planner','principal':'agent','adapter':adapter,'capabilitySHA256':'1'*64,'endpointIdentitySHA256':'2'*64}
        self.capability={'role':'dispatch-planner','principal':'agent','advisoryOnly':True,'tools':[]}
        self.binding['capabilitySHA256']=digest(self.capability)
        self.reply={'taskId':self.session.task['taskId'],'evidenceSHA256':self.session.task['evidenceSHA256'],'result':{'assetId':'battery','operation':'dispatch_kw','value':'3','unit':'kW'}}
    def adapter(self,exchange,guardian=lambda *_:True):
        exchange.endpoint_identity_sha256='2'*64
        return SpecialistAdapter(self.binding,exchange,guardian,self.capability)
    def test_pins_and_capability_enforced(self):
        self.setup_case('A2A')
        def exchange(*_):self.fail('Unverified binding reached transport')
        with self.assertRaises(ValueError):SpecialistAdapter(self.binding,exchange,lambda *_:True,self.capability)
        exchange.endpoint_identity_sha256='2'*64
        self.capability['tools']=['dispatch']
        with self.assertRaises(ValueError):SpecialistAdapter(self.binding,exchange,lambda *_:True,self.capability)
    def test_openclaw(self):
        self.setup_case('LOCAL_OPENCLAW')
        def exchange(body,headers):
            self.assertEqual(body['model'],'openclaw:agent');self.assertFalse(body['stream']);self.assertNotIn('tools',body)
            return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(self.reply)}}]}
        self.assertFalse(self.adapter(exchange).run(self.session)['actuationAuthorized'])
    def test_a2a(self):
        self.setup_case('A2A')
        def exchange(body,headers):
            self.assertEqual(headers['A2A-Version'],'1.0');self.assertEqual(body['method'],'message/send')
            return {'jsonrpc':'2.0','id':body['id'],'result':{'task':{'contextId':self.session.task['taskId'],'status':{'state':'completed'},'artifacts':[{'parts':[{'data':self.reply}]}]}}}
        self.assertFalse(self.adapter(exchange).run(self.session)['completionVerified'])
    def test_native_sdk_v1_text_profile_is_explicit_and_keeps_result_validation(self):
        self.setup_case('A2A')
        def exchange(body,headers):
            self.assertEqual(body['method'],'SendMessage');self.assertEqual(body['params']['message']['role'],'ROLE_USER')
            self.assertEqual(json.loads(body['params']['message']['parts'][0]['text'])['task']['principal'],'agent')
            self.assertFalse(body['params']['configuration']['returnImmediately']);self.assertNotIn('blocking',body['params']['configuration'])
            return {'jsonrpc':'2.0','id':body['id'],'result':{'task':{'contextId':self.session.task['taskId'],'status':{'state':'TASK_STATE_COMPLETED'},'artifacts':[{'parts':[{'text':json.dumps(self.reply)}]}]}}}
        exchange.endpoint_identity_sha256='2'*64
        result=SpecialistAdapter(self.binding,exchange,lambda *_:True,self.capability,a2a_profile='SDK_V1_TEXT').run(self.session)
        self.assertFalse(result['actuationAuthorized']);self.assertFalse(result['completionVerified'])
    def test_sdk_profile_does_not_silently_accept_legacy_wire(self):
        self.setup_case('A2A')
        def exchange(body,headers):
            return {'jsonrpc':'2.0','id':body['id'],'result':{'task':{'contextId':self.session.task['taskId'],'status':{'state':'completed'},'artifacts':[{'parts':[{'data':self.reply}]}]}}}
        exchange.endpoint_identity_sha256='2'*64
        with self.assertRaises(ValueError):SpecialistAdapter(self.binding,exchange,lambda *_:True,self.capability,a2a_profile='SDK_V1_TEXT').run(self.session)

    def test_guardian_denies_before_network(self):
        for adapter in ('A2A','LOCAL_OPENCLAW'):
            self.setup_case(adapter)
            def exchange(*_):self.fail('Denied task reached network')
            with self.assertRaises(ValueError):self.adapter(exchange,lambda *_:False).run(self.session)
    def test_transport_completion_is_not_task_result(self):
        self.setup_case('A2A')
        with self.assertRaises(ValueError):self.adapter(lambda *_:{'ok':True}).run(self.session)
    def test_openclaw_tool_escalation(self):
        self.setup_case('LOCAL_OPENCLAW')
        response={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(self.reply),'tool_calls':[{'name':'dispatch'}]}}]}
        with self.assertRaises(ValueError):self.adapter(lambda *_:response).run(self.session)

if __name__=='__main__':unittest.main()
