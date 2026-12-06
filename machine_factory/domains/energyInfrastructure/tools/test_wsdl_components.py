import unittest
from resolve_wsdl_components import resolve

W='http://www.w3.org/ns/wsdl'
BASE=f'''<description xmlns="{W}" xmlns:t="urn:test" targetNamespace="urn:test">
<interface name="I"><operation name="Op"/></interface>
<binding name="B" interface="t:I"><operation ref="t:Op"/></binding>
<service name="S" interface="t:I"><endpoint name="E" binding="t:B"/></service></description>'''

class ComponentTests(unittest.TestCase):
    def test_resolved_graph(self):
        r=resolve([('synthetic.wsdl',BASE.encode())])
        self.assertEqual(r['interfaceOperations'],1)
        self.assertEqual(len(r['endpoints']),1)
        self.assertFalse(r['wsdlProcessorQualified'])

    def reject(self,text,reason):
        with self.assertRaisesRegex(ValueError,reason):resolve([('synthetic.wsdl',text.encode())])

    def test_wrong_interface(self):self.reject(BASE.replace('interface="t:I"','interface="t:Missing"',1),'Binding interface')
    def test_wrong_operation(self):self.reject(BASE.replace('ref="t:Op"','ref="t:Missing"'),'outside selected interface')
    def test_wrong_endpoint(self):self.reject(BASE.replace('binding="t:B"','binding="t:Missing"'),'Endpoint binding')
    def test_duplicate_component(self):self.reject(BASE.replace('<binding','<interface name="I"/><binding'),'Duplicate WSDL')
    def test_duplicate_operation(self):self.reject(BASE.replace('<operation name="Op"/>','<operation name="Op"/><operation name="Op"/>'),'Duplicate interface')
    def test_unknown_prefix(self):self.reject(BASE.replace('ref="t:Op"','ref="unknown:Op"'),'Undeclared')
    def test_composition_refused(self):self.reject(BASE.replace('<interface','<include location="https://unlisted.invalid/a"/><interface',1),'composition')
    def test_wrong_service_interface(self):
        self.reject(BASE.replace('<binding','<interface name="J"/><binding',1).replace('service name="S" interface="t:I"','service name="S" interface="t:J"'),'mismatch')
    def test_foreign_interface_operation(self):
        self.reject(BASE.replace('<binding','<interface name="J"><operation name="Other"/></interface><binding',1).replace('ref="t:Op"','ref="t:Other"'),'outside selected interface')
    def test_entities_refused(self):self.reject('<!DOCTYPE description [<!ENTITY x "value">]>'+BASE,'DTD')

if __name__=='__main__':unittest.main()
