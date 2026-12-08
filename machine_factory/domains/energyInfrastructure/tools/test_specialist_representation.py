import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from specialist_certification import completion_status,load_policy

DOMAIN=Path(__file__).resolve().parents[1]
# Namespace identifiers are data from the pinned local template, not endpoints.
# Keep one namespace declaration instead of duplicating OWL-S IRIs in the test.
NAMESPACES=dict(value for _,value in ET.iterparse(DOMAIN/'agent-candidates/wsdl-xml/services.owl',events=['start-ns']))
RDF='{'+NAMESPACES['rdf']+'}'
SERVICE='{'+NAMESPACES['service']+'}'
PROCESS='{'+NAMESPACES['process']+'}'
RE='{urn:re:energy-infrastructure:vocabulary:1:}'

class Representation(unittest.TestCase):
    def test_template_references_and_unbound_grounding(self):
        # Structural local-profile check only, not OWL entailment/conformance.
        root=ET.parse(DOMAIN/'agent-candidates/wsdl-xml/services.owl').getroot()
        subjects={n.get(RDF+'about') for n in root if n.get(RDF+'about')}
        services=root.findall(SERVICE+'Service');self.assertEqual(len(services),2)
        for service in services:
            for relation in ('presents','describedBy','supports'):
                self.assertIn(service.find(SERVICE+relation).get(RDF+'resource'),subjects)
            self.assertEqual(service.find(RE+'certificationRequired').text,'true')
        for grounding in root.findall(RE+'DelegatedIntegrationGrounding'):
            self.assertEqual(grounding.find(RE+'bindingState').text,'UNBOUND')
        for process in root.findall(PROCESS+'AtomicProcess'):
            for param in list(process):self.assertIn(param.get(RDF+'resource'),subjects)
    def test_native_description_is_not_a_deployed_identity(self):
        description=json.loads((DOMAIN/'agent-candidates/wsdl-xml/agent-description.jsonld').read_text())
        self.assertEqual(description['interfaces'],[])
        self.assertEqual(description['re:state'],'TEMPLATE_NOT_BOUND_NOT_CERTIFIED')
        self.assertTrue((DOMAIN/'agent-candidates/wsdl-xml'/description['re:owlSDescription']['@id']).is_file())
    def test_current_release_is_incomplete_without_certificate(self):
        policy=json.loads((DOMAIN/'acceptance/specialist-certification-policy.json').read_text())
        self.assertEqual(policy['acceptedAssuranceClasses'],['INDEPENDENT_ORGANIZATIONAL'])
        self.assertFalse(policy['requireExternalAccreditation'])
        bound=load_policy(DOMAIN/'acceptance/specialist-certification-policy.json')
        issuer=bound['issuers']['john.teeter@urban.systems']
        import hashlib
        self.assertTrue(issuer['enabled'])
        self.assertTrue(Path(issuer['publicKeyFile']).is_absolute())
        self.assertEqual(hashlib.sha256(Path(issuer['publicKeyFile']).read_bytes()).hexdigest(),issuer['publicKeyFileSHA256'])
        self.assertEqual(issuer['publicKeyFileSHA256'],'bec061475c271fade930b4a7228f5c2d1c3a6d23acab76a23a27cb89e6c5803c')
        result=completion_status(None,None,policy,{},DOMAIN,now_ms=0,openssl='not-invoked')
        self.assertFalse(result['complete']);self.assertFalse(result['domainAdmission'])

if __name__=='__main__':unittest.main()
