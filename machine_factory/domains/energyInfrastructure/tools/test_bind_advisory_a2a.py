import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from bind_advisory_a2a import DOMAIN, load_roles, private_output, verify_identity

class BindingTests(unittest.TestCase):
    def setUp(self):
        self.row=load_roles(DOMAIN/'agent-candidates/energy-advisory/roles.json')[0]
        r=self.row;self.client=SimpleNamespace(url=urlsplit('https://localhost:8090'),pin='a'*64)
        self.record={'assistantId':r['principal'],'version':1,'tools':[], 'model':r['model'],'systemPrompt':r['systemPrompt'],
            'capabilityScope':['energy.advisory.'+r['role']], 'metadata':{'role':r['role'],'principal':r['principal'],
            'capabilitySHA256':r['capabilitySHA256'],'ownerId':'owner','scope':'ADVISORY_ONLY_NOT_CERTIFIED'}}
        self.card={'name':'Assistant '+r['principal'],'version':'1','supportedInterfaces':[{'url':'https://localhost:8090/assistants/'+r['principal']+'/a2a','protocolBinding':'JSONRPC','protocolVersion':'1.0'}],
            'securitySchemes':{'re-mtls':{'mtlsSecurityScheme':{}}},'securityRequirements':[{'schemes':{'re-mtls':{}}}]}
    def test_exact_identity(self):
        self.assertEqual(verify_identity(self.client,self.row,self.record,self.card,'owner')['principal'],self.row['principal'])
    def test_configuration_and_authority_drift_refused(self):
        for key,value in [('tools',['dispatch']),('systemPrompt','changed'),('capabilityScope',['write']),('model','other')]:
            changed=copy.deepcopy(self.record);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):verify_identity(self.client,self.row,changed,self.card,'owner')
        with self.assertRaises(ValueError):verify_identity(self.client,self.row,self.record,self.card,'other-owner')
    def test_card_endpoint_version_and_security_drift_refused(self):
        for key,value in [('version','2'),('supportedInterfaces',[]),('securitySchemes',{}),('securityRequirements',[])]:
            changed=copy.deepcopy(self.card);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):verify_identity(self.client,self.row,self.record,changed,'owner')
    def test_runtime_state_not_in_repository_or_reused(self):
        with self.assertRaises(ValueError):private_output(DOMAIN/'runtime-state-not-created')
        with tempfile.TemporaryDirectory() as parent:
            path=private_output(Path(parent)/'state')
            self.assertEqual(path.stat().st_mode&0o777,0o700)
            with self.assertRaises(FileExistsError):private_output(path)

if __name__=='__main__':unittest.main()
