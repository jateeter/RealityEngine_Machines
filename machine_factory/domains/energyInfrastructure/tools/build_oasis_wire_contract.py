#!/usr/bin/env python3
"""Derive declared EI binding facts and selected W3C defaults, never repair upstream."""
import argparse
import hashlib
import json
from pathlib import Path
from inventory_oasis_wire import WSDL, SOAP, ROOT, inventory, parse, qname
from probe_xsd11 import bounded_xml, deny_network
from resolve_wsdl_components import resolve

HTTP = WSDL+'/http'
EXT = 'http://www.w3.org/ns/wsdl-extensions'
RR = 'http://www.w3.org/2003/05/soap/mep/request-response/'
SR = 'http://www.w3.org/2003/05/soap/mep/soap-response/'


def defaults(binding, operation, interface_operation):
    kind = binding.get('type')
    pattern = interface_operation.get('pattern')
    facts = {'bindingType': kind, 'wsdlMEP': pattern,
             'qualification': 'NOT_QUALIFIED', 'issues': []}
    if kind == SOAP:
        version = binding.get('{'+SOAP+'}version', '1.2')
        action = operation.get('{'+SOAP+'}action')
        facts.update(soapVersion=version, soapVersionOrigin='DECLARED' if binding.get('{'+SOAP+'}version') else 'W3C_DEFAULT',
                     protocol=binding.get('{'+SOAP+'}protocol'), soapActionDeclared=action)
        if version == '1.2':
            mep = operation.get('{'+SOAP+'}mep') or binding.get('{'+SOAP+'}mepDefault')
            if mep is None:
                if pattern == WSDL+'/in-out':
                    mep = RR
                else:
                    facts['issues'].append('SOAP12_DEFAULT_REQUIRES_IN_OUT_2080')
            facts.update(soapMEP=mep, soapActionFeature=action,
                         httpMethod='POST' if mep == RR else 'GET' if mep == SR else None,
                         actionRule='NO_VALUE_WHEN_ABSENT_W3C_ADJUNCTS_5_10_3')
        elif version == '1.1':
            facts.update(soapMEP='IGNORED_BY_SOAP11_NOTE', httpMethod='POST',
                         soapActionHeader='"'+action+'"' if action is not None else '""',
                         actionRule='EMPTY_QUOTED_HEADER_DEFAULT_SOAP11_NOTE_2_3',
                         inOnlyResponse='UNDEFINED_BY_SOAP11_NOTE_2_2')
        else:
            facts['issues'].append('UNSUPPORTED_SOAP_VERSION')
    elif kind == HTTP:
        safe = interface_operation.get('{'+EXT+'}safe', 'false') in {'true', '1'}
        method = operation.get('{'+HTTP+'}method') or binding.get('{'+HTTP+'}methodDefault') or ('GET' if safe else 'POST')
        location = operation.get('{'+HTTP+'}location')
        facts.update(httpMethod=method, locationDeclared=location,
                     locationRule='ENDPOINT_ADDRESS_WHEN_ABSENT_W3C_ADJUNCTS_6_4_6',
                     inputSerialization=operation.get('{'+HTTP+'}inputSerialization', 'application/x-www-form-urlencoded' if method in {'GET','DELETE'} else 'application/xml'),
                     outputSerialization=operation.get('{'+HTTP+'}outputSerialization', 'application/xml'),
                     faultSerialization=operation.get('{'+HTTP+'}faultSerialization', 'application/xml'),
                     successfulHTTPStatus=202 if pattern == WSDL+'/in-only' else 204 if pattern == WSDL+'/robust-in-only' else None,
                     responseBodyRule='EMPTY_FOR_ONE_MESSAGE_EXCHANGE',
                     querySeparator=operation.get('{'+HTTP+'}queryParameterSeparator') or binding.get('{'+HTTP+'}queryParameterSeparatorDefault', '&'))
        if location and '#' in location:
            facts['issues'].append('HTTP_LOCATION_FRAGMENT_FORBIDDEN')
    else:
        facts['issues'].append('UNSUPPORTED_BINDING_TYPE')
    return facts


def build(documents):
    resolve(documents)
    lanes = []
    sources = []
    for source, data in documents:
        tree, scopes = parse(data)
        ns = tree.get('targetNamespace')
        interfaces = {qname(i.get('name'), {'':ns}):i for i in tree.findall('{'+WSDL+'}interface')}
        sources.append({'path':source,'sha256':hashlib.sha256(data).hexdigest()})
        for b in tree.findall('{'+WSDL+'}binding'):
            interface = interfaces[qname(b.get('interface'), scopes[b])]
            operations = {qname(o.get('name'), {'':ns}):o for o in interface.findall('{'+WSDL+'}operation')}
            for op in b.findall('{'+WSDL+'}operation'):
                ref = qname(op.get('ref'),scopes[op]); abstract = operations[ref]
                messages = [{'direction':m.tag.rsplit('}',1)[-1], 'element':qname(m.get('element'),scopes[m])}
                            for m in abstract if m.get('element')]
                lanes.append({'source':source,'binding':qname(b.get('name'),{'':ns}),
                              'interface':qname(b.get('interface'),scopes[b]),'operation':ref,
                              'messages':messages,'businessReply':'SEPARATE_OPERATION_NOT_HTTP_RESPONSE' if abstract.get('pattern') == WSDL+'/in-only' else 'PER_MESSAGE_EXCHANGE_PATTERN',
                              **defaults(b,op,abstract)})
    return {'kind':'EI_BINDING_CONTRACT_SELECTED_RULES_NOT_FULL_QUALIFICATION',
            'sources':sources,'lanes':lanes,'fullConformance':False,'domainAdmission':False,
            'wsdlQualified':False,'wireQualified':False}


def run(catalog_root, report_path):
    root=Path(catalog_root).resolve();report=json.loads(Path(report_path).read_text())
    audit=json.loads((ROOT/'acceptance/oasis-archive-audit.json').read_text());attempts=[]
    with deny_network(attempts):
        inspected=inventory(root,report,audit)
        result=build([(a['path'],bounded_xml(root/a['path'])) for a in inspected['artifacts'] if a['path'].endswith('.wsdl')])
    result['networkAttempts']=attempts
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog-root',type=Path,required=True)
    p.add_argument('--catalog-report',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.catalog_root,a.catalog_report),indent=2))


def check(root=ROOT):
    root=Path(root)
    data=json.loads((root/'acceptance/oasis-w05-wire-contract.json').read_text())
    baseline=json.loads((root/'acceptance/oasis-wire-inventory.json').read_text())
    expected={(b['source'], '{'+b['interface'].split('}')[0][1:]+'}'+b['name'], op)
              for b in baseline['bindings'] for op in b['operations']}
    actual={(r['source'],r['binding'],r['operation']) for r in data['lanes']}
    errors=[]
    if actual!=expected or len(actual)!=len(data['lanes']):errors.append('Wire lane denominator mismatch')
    operations={(o['source'],o['interface'], '{'+o['interface'].split('}')[0][1:]+'}'+o['name']):o for o in baseline['operations']}
    for row in data['lanes']:
        original=operations[(row['source'],row['interface'],row['operation'])]
        if row['messages']!=original['messages'] or row['wsdlMEP']!=original['pattern']:
            errors.append('Wire contract changes declared messages/MEP')
        if row['qualification']!='NOT_QUALIFIED':errors.append('Static facts cannot qualify wire lanes')
    if any(data[k] is not False for k in ['fullConformance','domainAdmission','wsdlQualified','wireQualified']):
        errors.append('Static contract cannot grant qualification/admission')
    return errors
