import unittest
import xml.etree.ElementTree as ET
from build_oasis_wire_contract import defaults, WSDL, SOAP, HTTP, EXT, RR

class DefaultsTests(unittest.TestCase):
    def facts(self,kind,pattern='in-only',binding=None,operation=None,abstract=None):
        return defaults(ET.Element('binding',{'type':kind,**(binding or {})}),
                        ET.Element('operation',operation or {}),
                        ET.Element('operation',{'pattern':WSDL+'/'+pattern,**(abstract or {})}))
    def test_soap12_missing_mep_is_blocked_not_invented(self):
        r=self.facts(SOAP);self.assertEqual(r['soapVersion'],'1.2');self.assertIsNone(r['soapMEP'])
        self.assertEqual(r['issues'],['SOAP12_DEFAULT_REQUIRES_IN_OUT_2080'])
    def test_soap12_in_out_default(self):
        r=self.facts(SOAP,'in-out');self.assertEqual(r['soapMEP'],RR);self.assertEqual(r['httpMethod'],'POST')
    def test_soap12_explicit_mep(self):
        r=self.facts(SOAP,operation={'{'+SOAP+'}mep':RR});self.assertFalse(r['issues']);self.assertEqual(r['soapMEP'],RR)
    def test_operation_mep_overrides_binding(self):
        r=self.facts(SOAP,binding={'{'+SOAP+'}mepDefault':'urn:other'},operation={'{'+SOAP+'}mep':RR});self.assertEqual(r['soapMEP'],RR)
    def test_soap12_absent_action_is_no_value(self):self.assertIsNone(self.facts(SOAP)['soapActionFeature'])
    def test_soap11_absent_action_empty_quoted_header(self):
        r=self.facts(SOAP,binding={'{'+SOAP+'}version':'1.1'});self.assertEqual(r['soapActionHeader'],'""');self.assertFalse(r['issues'])
    def test_soap11_declared_action(self):
        r=self.facts(SOAP,binding={'{'+SOAP+'}version':'1.1'},operation={'{'+SOAP+'}action':'urn:action'});self.assertEqual(r['soapActionHeader'],'"urn:action"')
    def test_http_post_and_xml_defaults(self):
        r=self.facts(HTTP);self.assertEqual(r['httpMethod'],'POST');self.assertEqual(r['inputSerialization'],'application/xml');self.assertEqual(r['successfulHTTPStatus'],202);self.assertIsNone(r['locationDeclared'])
    def test_http_safe_get_default(self):
        r=self.facts(HTTP,abstract={'{'+EXT+'}safe':'true'});self.assertEqual(r['httpMethod'],'GET');self.assertEqual(r['inputSerialization'],'application/x-www-form-urlencoded')
    def test_method_override_order(self):
        r=self.facts(HTTP,binding={'{'+HTTP+'}methodDefault':'PUT'},operation={'{'+HTTP+'}method':'DELETE'});self.assertEqual(r['httpMethod'],'DELETE')
    def test_binding_method_override(self):
        r=self.facts(HTTP,binding={'{'+HTTP+'}methodDefault':'PUT'},abstract={'{'+EXT+'}safe':'true'});self.assertEqual(r['httpMethod'],'PUT')
    def test_location_fragment_is_refused(self):self.assertIn('HTTP_LOCATION_FRAGMENT_FORBIDDEN',self.facts(HTTP,operation={'{'+HTTP+'}location':'/x#frag'})['issues'])
    def test_unsupported_binding_stays_unqualified(self):self.assertTrue(self.facts('urn:unknown')['issues'])

if __name__=='__main__':unittest.main()
