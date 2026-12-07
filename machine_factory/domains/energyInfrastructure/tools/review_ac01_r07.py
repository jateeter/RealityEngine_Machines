#!/usr/bin/env python3
"""Verify R07 scope integrity; no protocol, live agent or conformance qualification."""
import hashlib
import json
from pathlib import Path
from verify_compliance_scope import check as compliance_check
ROOT=Path(__file__).resolve().parents[1]


def validate_scope(scope):
    errors=[]
    def require(ok,msg):
        if not ok:errors.append(msg)
    require(scope['deliveryModel']=='MCP_A2A_SPECIALIST_AGENT_INTEGRATION','Owner integration path changed')
    require(scope['actualUtilityWire']=='PROJECT_AC01UTILITY1_MTLS_SIGNED_JSON','Project framing mislabeled')
    require(scope['qualifiedOasisOperations']==[] and scope['oasisOperationQualification']=='NONE_ESTABLISHED_BY_AC01','Unsupported operation qualification claim')
    require(scope['unsupportedEiOperationErrorContract']=='NOT_QUALIFIED','Unverified EI error behavior promoted')
    require(scope['nativeSoapWsdlToolchainRequired'] is False and scope['specialistSoapWsdlRequiredWhenSelectedPeerNeedsIt'] is True,'Conditional specialist boundary changed')
    require(all(scope[k] is False for k in ['fullConformance','specialistIntegrationQualified','signedCertificateIssued','completeCaseExecuted','domainAdmission']),'Review cannot grant conformance or authority')
    required={'PROJECT_UTILITY','NATIVE_SERVICE','OASIS_EI','MCP_A2A','SOAP_WSDL_XML','FSGIM_OPC_DI','BEDES_BUILDINGSYNC','ISO4217','ISO3166','BACNET_MQTT','CTS_NIST'}
    require(len(scope['rows'])==len(required) and {r['id'] for r in scope['rows']}==required,'Applicability row inventory changed')
    require(all(r['supportedScope'] and r['limitation'] for r in scope['rows']),'Scope or limitation omitted')
    return errors


def assess(root=ROOT):
    root=Path(root);read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    scope=read('acceptance/ac01-r07-supported-profile.json');errors=compliance_check(root)+validate_scope(scope)
    if errors:raise ValueError('; '.join(errors))
    names=['acceptance/ac01-r07-supported-profile.json','standards-compliance.json','assets/cts-integration-profile.json','assets/fsgim-authority-policy.json','assets/fsgim-integration-context.json','assets/bedes-energy-binding.json','assets/bedes-electrical-binding.json','assets/iso4217-currency-context.json','assets/iso3166-country-context.json','assets/bacnet-btm-integration.json','tools/utility_tls_peer.py']
    return {'kind':'AC01_R07_APPLICABILITY_AUDIT_NOT_CONFORMANCE','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'additionalSourceHashes':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in names},'scopeRows':len(scope['rows']),'scopeIntegrityPass':True,'qualifiedOasisOperations':[],'liveMcpA2aBindingQualified':False,'actualUtilityFramingIsOasis':False,'normativeFsgimEquivalenceVerified':False,'fullIsoCountryCollectionVerified':False,'formalDisposition':'PENDING_INDEPENDENT_REVIEW','signedCertificateIssued':False,'completeCaseExecuted':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__':print(json.dumps(assess(),indent=2))
