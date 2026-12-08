import unittest
from specialist_behaviors import digest
from specialist_identity import authenticate_context,validate_context,inspect_openclaw_config

class Identity(unittest.TestCase):
    def fixture(self):
        artifacts=[{'kind':'WSDL','uri':'urn:test:wsdl','sha256':'1'*64},{'kind':'XSD','uri':'urn:test:xsd','sha256':'2'*64}]
        cap={'principal':'wsdl-xml-specialist','executionContextSHA256':digest(artifacts),'operations':['inspect-wsdl','validate-xml']}
        context={'contextId':'test-context','adapter':'A2A','principal':cap['principal'],'endpoint':'https://localhost:8090/a2a','endpointIdentitySHA256':'3'*64,'capabilitySHA256':digest(cap),'artifacts':artifacts}
        obs={'endpoint':context['endpoint'],'certificateSHA256':'3'*64,'principal':cap['principal'],'capabilitySHA256':digest(cap),'authenticated':True}
        return context,cap,obs
    def test_entries_identity_not_list_assumption(self):
        c={'agents':{'entries':{'main':{},'specialist':{'model':{'primary':'test-model'}}}}}
        result=inspect_openclaw_config(c,'specialist')
        self.assertEqual(result['namedAgentCount'],2);self.assertTrue(result['configured'])
        self.assertFalse(result['runtimeAuthenticated']);self.assertFalse(result['capabilityQualified'])
        self.assertNotIn('model',result)
        c['agents']['list']=[]
        with self.assertRaises(ValueError):inspect_openclaw_config(c,'specialist')
    def test_bound_does_not_imply_execution(self):
        c,p,o=self.fixture();r=authenticate_context(c,p,lambda _:o)
        self.assertFalse(r['liveModelQualified']);self.assertFalse(r['wireQualified']);self.assertFalse(r['actuationAuthorized'])
    def test_identity_mismatch(self):
        for key,value in [('principal','other'),('certificateSHA256','4'*64),('authenticated',False),('endpoint','https://other/a2a'),('capabilitySHA256','5'*64)]:
            c,p,o=self.fixture();o[key]=value
            with self.assertRaises(ValueError):authenticate_context(c,p,lambda _:o)
    def test_artifact_and_capability_drift(self):
        c,p,o=self.fixture();c['artifacts'][0]['sha256']='6'*64
        with self.assertRaises(ValueError):authenticate_context(c,p,lambda _:o)
        c,p,o=self.fixture();p['operations'].append('execute-soap')
        with self.assertRaises(ValueError):authenticate_context(c,p,lambda _:o)
    def test_wdsl_url_is_not_agent_identity(self):
        c,p,o=self.fixture();c['endpoint']='http://specialist.invalid:8090/a2a'  # insecure-transport: negative-test
        with self.assertRaises(ValueError):validate_context(c)
        c,p,o=self.fixture();c['artifacts']=c['artifacts'][:1]
        with self.assertRaises(ValueError):validate_context(c)

if __name__=='__main__':unittest.main()
