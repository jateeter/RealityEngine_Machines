#!/usr/bin/env python3
"""ISO 4217 identity/decimal context; no FX, trade authority or EI conformance."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from probe_xsd11 import bounded_xml, ROOT

LEGACY_SHA256 = 'db723d782112e1e41ddc43f9e372cf89a08d6a3e22ccd9b6680eefa3da61a910'
LEGACY_BLOB = '4065c7699b3d0b7282da868a2ad3574f07fc3639'
LEGACY_NS = 'urn:un:unece:uncefact:codelist:standard:5:ISO42173A:2010-04-07'
XSD = 'http://www.w3.org/2001/XMLSchema'


def load_catalog(root=ROOT):
    root=Path(root)
    profile=json.loads((root/'assets/iso4217-currency-context.json').read_text())
    data=(root/'assets/iso4217-currency-catalog.json').read_bytes()
    if hashlib.sha256(data).hexdigest()!=profile['catalogSHA256']:
        raise ValueError('Pinned currency catalog changed')
    return json.loads(data)


def inspect_legacy(path):
    data=bounded_xml(path)
    if hashlib.sha256(data).hexdigest()!=LEGACY_SHA256 or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=LEGACY_BLOB:
        raise ValueError('Historical implementation-copy pin mismatch')
    tree=ET.fromstring(data)
    values=[e.get('value') for e in tree.iter('{'+XSD+'}enumeration')]
    if tree.get('targetNamespace')!=LEGACY_NS or len(values)!=184 or len(set(values))!=181:
        raise ValueError('Historical code-list identity mismatch')
    return {'sha256':LEGACY_SHA256,'gitBlobSHA1':LEGACY_BLOB,'namespace':LEGACY_NS,
            'codeListVersion':'2010-04-07','enumerationOccurrences':len(values),'alphabeticCodes':sorted(set(values)),
            'authoritativeUNECEByteEquality':'NOT_ESTABLISHED','candidateAcceptedForNormativeClosure':False}


def build(current, historical, legacy, profile):
    profile=json.loads(Path(profile).read_text())
    records=[]
    for path, list_id, context in [(current,'list-one','CURRENT_LIST'),(historical,'list-three','HISTORICAL_LIST')]:
        raw=bounded_xml(path);pin=next(s for s in profile['sources'] if s['id']==list_id)
        if hashlib.sha256(raw).hexdigest()!=pin['sha256']:
            raise ValueError('ISO maintenance snapshot digest mismatch')
        tree=ET.fromstring(raw)
        if tree.tag!='ISO_4217' or tree.get('Pblshd')!=pin['publicationDate']:
            raise ValueError('ISO maintenance snapshot identity mismatch')
        for entry in tree[0]:
            alpha=entry.findtext('Ccy')
            if not alpha:continue  # Entity entries without an assigned currency are not codes.
            numeric=entry.findtext('CcyNbr');minor=entry.findtext('CcyMnrUnts')
            if not re.fullmatch('[A-Z]{3}',alpha) or (numeric is not None and not re.fullmatch('[0-9]{3}',numeric)):
                raise ValueError('Invalid ISO currency identity')
            if minor is None:unit=None;unit_status='NOT_PROVIDED'
            elif minor=='N.A.':unit=None;unit_status='NOT_APPLICABLE'
            elif re.fullmatch('[0-9]',minor):unit=int(minor);unit_status='DEFINED'
            else:raise ValueError('Unrecognized minor-unit metadata')
            records.append({'alphabeticCode':alpha,'numericCode':numeric,'minorUnit':unit,'minorUnitStatus':unit_status,
                            'listContext':context,'listId':list_id,'publicationDate':pin['publicationDate'],
                            'sourceSHA256':pin['sha256'],'withdrawalDate':entry.findtext('WthdrwlDt')})
    unique={json.dumps(r,sort_keys=True):r for r in records}
    rows=sorted(unique.values(),key=lambda r:(r['listContext'],r['alphabeticCode'],r['numericCode'] or '',r['withdrawalDate'] or ''))
    return {'kind':'PINNED_ISO4217_CODE_FACTS_NOT_TRADE_AUTHORITY','standardId':'OP24','sources':profile['sources'],
            'records':rows,'legacyEI':inspect_legacy(legacy),'fullConformance':False,'domainAdmission':False}


def identity(catalog, code, context='CURRENT_LIST', withdrawal_date=None):
    if not isinstance(code,str) or not re.fullmatch('[A-Z]{3}|[0-9]{3}',code):
        raise ValueError('ISO alphabetic or three-digit string code required')
    if context not in {'CURRENT_LIST','HISTORICAL_LIST'}:
        raise ValueError('Explicit supported list context required')
    rows=[r for r in catalog['records'] if r['listContext']==context and code in (r['alphabeticCode'],r['numericCode'])
          and (withdrawal_date is None or r['withdrawalDate']==withdrawal_date)]
    if len(rows)!=1:raise ValueError('Unknown or ambiguous currency in pinned list context')
    return {'standardId':'OP24',**rows[0]}


def value(catalog, amount, code, kind='AMOUNT', per_unit=None, context='CURRENT_LIST', withdrawal_date=None):
    if not isinstance(amount,str) or len(amount)>200 or not re.fullmatch(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?',amount):
        raise ValueError('Bounded exact decimal string required')
    if kind not in {'AMOUNT','UNIT_PRICE'} or (kind=='UNIT_PRICE' and (not isinstance(per_unit,str) or not 1<=len(per_unit)<=64 or any(c in per_unit for c in '\r\n'))) or (kind=='AMOUNT' and per_unit is not None):
        raise ValueError('Amount/price role and unit basis must be explicit')
    currency=identity(catalog,code,context,withdrawal_date)
    number=Decimal(amount);digits=number.as_tuple().digits;exponent=number.as_tuple().exponent
    trailing=0
    for digit in reversed(digits):
        if digit!=0:break
        trailing+=1
    scale=0 if number.is_zero() else max(0,-exponent-trailing)
    compatible=scale<=currency['minorUnit'] if currency['minorUnitStatus']=='DEFINED' else None
    return {'kind':kind,'decimal':amount,'currency':dict(currency),'perUnit':per_unit,
            'minorUnitCompatible':compatible,'rounded':False,'fxConversionPerformed':False}


def ei_compatibility(catalog, code, context='CURRENT_LIST', withdrawal_date=None):
    currency=identity(catalog,code,context,withdrawal_date)
    return {'wireCodeListVersion':catalog['legacyEI']['codeListVersion'],
            'alphabeticCode':currency['alphabeticCode'],
            'representableInPinnedEIList':currency['alphabeticCode'] in catalog['legacyEI']['alphabeticCodes'],
            'candidateAcceptedForNormativeClosure':False,'currencyRewritten':False,'fullConformance':False}


def check(root=ROOT):
    root=Path(root);errors=[]
    profile=json.loads((root/'assets/iso4217-currency-context.json').read_text());catalog=load_catalog(root)
    if profile['standardId']!='OP24' or catalog['standardId']!='OP24' or catalog['sources']!=profile['sources']:
        errors.append('ISO4217 authority/snapshot mismatch')
    if catalog['legacyEI']['sha256']!=LEGACY_SHA256 or catalog['legacyEI']['gitBlobSHA1']!=LEGACY_BLOB:
        errors.append('EI historical currency candidate pin mismatch')
    if len(catalog['legacyEI']['alphabeticCodes'])!=181 or catalog['legacyEI']['candidateAcceptedForNormativeClosure'] is not False:
        errors.append('Historical candidate facts cannot grant normative closure')
    if any(catalog[k] is not False for k in ['fullConformance','domainAdmission']):
        errors.append('Currency facts cannot grant conformance/admission')
    standards=json.loads((root/'standards-inventory.json').read_text())['standards']
    if not any(s['id']=='OP24' and s['selection']=='OWNER_SELECTED_CURRENCY_AUTHORITY' for s in standards):
        errors.append('Missing owner-selected ISO4217 standard')
    return errors


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--current',required=True,type=Path);parser.add_argument('--historical',required=True,type=Path)
    parser.add_argument('--legacy',required=True,type=Path)
    parser.add_argument('--profile',type=Path,default=ROOT/'assets/iso4217-currency-context.json')
    args=parser.parse_args()
    print(json.dumps(build(args.current,args.historical,args.legacy,args.profile),indent=2))
