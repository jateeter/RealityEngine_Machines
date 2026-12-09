#!/usr/bin/env python3
"""Bind existing tool-free A2A assistants and exercise real advisory tasks.

No signer, actuator, certificate issuer, container installer or PE write lives
here. Caller supplies a private canonical TLS context/material and approved
endpoint pin. Production completion remains subject to separate certification.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import ssl
import time
import uuid
from urllib.parse import urlsplit
from specialist_adapters import SpecialistAdapter,PinnedHTTPS
from specialist_behaviors import SpecialistSession,digest,canonical,ROLES

DOMAIN=Path(__file__).resolve().parents[1]


def private_json(path):
    path=Path(path);s=path.lstat()
    if path.is_symlink() or not path.is_file() or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1 or s.st_size>1048576:raise ValueError('Private owned single-link JSON required')
    return json.loads(path.read_text())


def private_output(path):
    path=Path(path).absolute()
    if any((p/'.git').exists() for p in [path,*path.parents]):
        raise ValueError('Runtime binding state must remain outside source repositories')
    path.mkdir(mode=0o700,parents=False,exist_ok=False)
    return path


def write_private(path,value):
    path=Path(path)
    with path.open('x') as f:
        path.chmod(0o600);f.write(json.dumps(value,indent=2)+'\n')


def load_roles(path):
    data=json.loads(Path(path).read_text());rows=data['roles']
    if data['kind']!='ADVISORY_ROLE_TEMPLATES_NOT_LIVE_BINDINGS' or len(rows)!=3 or {r['role'] for r in rows}!=set(ROLES):raise ValueError('Existing three-role advisory scope required')
    for row in rows:
        expected={'role':row['role'],'principal':row['principal'],'advisoryOnly':True,'tools':[]}
        if row['capability']!=expected or row['capabilitySHA256']!=digest(expected) or row['a2aProfile']!='SDK_V1_TEXT':raise ValueError('Reviewed role/capability/profile differs')
        if not re.fullmatch('[A-Za-z0-9_.-]{1,100}',row['principal']) or row['model']!='nemotron-3-nano:4b-mlx':raise ValueError('Bounded principal and selected universe model required')
    return rows


class RegistryClient:
    def __init__(self,base,context,pin):
        self.url=urlsplit(base);self.context=context;self.pin=pin
        if self.url.scheme!='https' or not self.url.hostname or self.url.path not in ('','/') or self.url.query or self.url.fragment or self.url.username or self.url.password:raise ValueError('Explicit HTTPS service base required')
        if not re.fullmatch('[0-9a-f]{64}',pin) or context.minimum_version!=ssl.TLSVersion.TLSv1_3 or context.maximum_version!=ssl.TLSVersion.TLSv1_3 or context.verify_mode!=ssl.CERT_REQUIRED or not context.check_hostname:raise ValueError('Pinned canonical authenticated context required')
    def request(self,method,path,value=None):
        connection=http.client.HTTPSConnection(self.url.hostname,self.url.port or 443,context=self.context,timeout=10)
        try:
            connection.connect()
            if hashlib.sha256(connection.sock.getpeercert(binary_form=True)).hexdigest()!=self.pin:raise ValueError('Assistant registry certificate differs')
            connection.request(method,path,None if value is None else canonical(value),{'Content-Type':'application/json','Accept':'application/json'})
            response=connection.getresponse();raw=response.read(65537)
            if response.status not in (200,201) or len(raw)>65536:raise ValueError('Bounded registry request failed; no redirect/retry')
            return json.loads(raw)
        finally:connection.close()


def verify_identity(client,row,record,card,owner):
    principal=row['principal'];base=client.url.geturl().rstrip('/');endpoint=base+'/assistants/'+principal+'/a2a'
    expected_meta={'role':row['role'],'principal':principal,'capabilitySHA256':row['capabilitySHA256'],'ownerId':owner,'scope':'ADVISORY_ONLY_NOT_CERTIFIED'}
    if (record.get('assistantId')!=principal or record.get('tools')!=[] or record.get('metadata')!=expected_meta
            or record.get('model')!=row['model'] or record.get('systemPrompt')!=row['systemPrompt']
            or record.get('capabilityScope')!=['energy.advisory.'+row['role']]):raise ValueError('Named assistant/configuration/capability differs')
    if card.get('name')!='Assistant '+principal or card.get('version')!=str(record['version']):raise ValueError('Agent Card does not identify the exact assistant version')
    if not any(i.get('url')==endpoint and i.get('protocolBinding')=='JSONRPC' and i.get('protocolVersion')=='1.0' for i in card.get('supportedInterfaces',[])):raise ValueError('Exact native A2A 1.0 endpoint not advertised')
    if 'mtlsSecurityScheme' not in card.get('securitySchemes',{}).get('re-mtls',{}) or not any('re-mtls' in r.get('schemes',{}) for r in card.get('securityRequirements',[])):raise ValueError('Agent Card does not declare enforced mTLS')
    return {'role':row['role'],'principal':principal,'adapter':'A2A','capabilitySHA256':row['capabilitySHA256'],'endpointIdentitySHA256':client.pin}


def register(base,context,pin,roles_path,output):
    rows=load_roles(roles_path);client=RegistryClient(base,context,pin)
    output=private_output(output);owner=str(uuid.uuid4())
    write_private(output/'registration-intent.json',{'ownerId':owner,'base':base,'principals':[r['principal'] for r in rows],'certificationComplete':False})
    bindings=[]
    for row in rows:
        body={'assistantId':row['principal'],'graphId':'default','model':row['model'],'tools':[],
              'capabilityScope':['energy.advisory.'+row['role']],'systemPrompt':row['systemPrompt'],
              'metadata':{'role':row['role'],'principal':row['principal'],'capabilitySHA256':row['capabilitySHA256'],'ownerId':owner,'scope':'ADVISORY_ONLY_NOT_CERTIFIED'}}
        # Existing identities are not adopted or overwritten: POST must create.
        record=client.request('POST','/assistants',body)
        write_private(output/(row['principal']+'-created.json'),{'ownerId':owner,'record':record})
        if record.get('version')!=1:raise ValueError('New assistant did not start at version one')
        card=client.request('GET','/assistants/'+row['principal']+'/.well-known/agent-card.json')
        binding=verify_identity(client,row,record,card,owner)
        bindings.append({'binding':binding,'endpoint':base.rstrip('/')+'/assistants/'+row['principal']+'/a2a','cardSHA256':digest(card),'assistantVersion':record['version'],'configurationSHA256':digest(record),'a2aProfile':'SDK_V1_TEXT'})
    value={'kind':'AUTHENTICATED_TASK_OWNED_ADVISORY_BINDINGS_UNCERTIFIED','ownerId':owner,'rolesSHA256':hashlib.sha256(Path(roles_path).read_bytes()).hexdigest(),'base':base,'bindings':bindings,'actuationAuthorized':False,'certificationComplete':False,'domainAdmission':False}
    write_private(output/'bindings.json',value);return value


def exercise(binding_file,roles_path,context,output,selected_role=None):
    config=private_json(binding_file);rows=load_roles(roles_path);output=Path(output).absolute()
    if config['rolesSHA256']!=hashlib.sha256(Path(roles_path).read_bytes()).hexdigest():raise ValueError('Reviewed role templates changed')
    output=private_output(output);results=[]
    if selected_role is not None:
        if selected_role not in ROLES:raise ValueError('Existing advisory role required')
        rows=[r for r in rows if r['role']==selected_role]
    for row in rows:
        entry=next(e for e in config['bindings'] if e['binding']['role']==row['role']);binding=entry['binding']
        client=RegistryClient(config['base'],context,binding['endpointIdentitySHA256'])
        record=client.request('GET','/assistants/'+row['principal']);card=client.request('GET','/assistants/'+row['principal']+'/.well-known/agent-card.json')
        if verify_identity(client,row,record,card,config['ownerId'])!=binding or digest(card)!=entry['cardSHA256'] or digest(record)!=entry['configurationSHA256']:raise ValueError('Live binding/card changed before task')
        evidence={'evidenceRefs':['synthetic-pcc-001'],'pccImportKw':'8.276896','carbonIntensityStatus':'UNCOMPUTED_NO_QUALIFIED_EMISSIONS_FACTORS','syntheticOnly':True}
        if row['role']=='dispatch-planner':evidence['allowedAssets']={'battery':{'minimumKw':'-2','maximumKw':'2'}}
        if row['role']=='assurance-analyst':
            evidence['evidenceRefs']=['synthetic-readback-001']
            evidence['readback']={'evidenceRef':'synthetic-readback-001','assetId':'battery','requestedKw':'1','observedKw':'1','nativeAcknowledgement':'ACK','syntheticOnly':True,'physicalCompletionVerified':False}
        session=SpecialistSession(row['role'],row['principal'],evidence);raw_exchange=PinnedHTTPS(entry['endpoint'],context,binding['endpointIdentitySHA256']);captured={}
        def exchange(body,headers):
            captured['requestSHA256']=digest(body);response=raw_exchange(body,headers);captured['response']=response;return response
        exchange.endpoint_identity_sha256=raw_exchange.endpoint_identity_sha256
        guardian=lambda task,approved:task==session.task and approved==binding
        adapter=SpecialistAdapter(binding,exchange,guardian,row['capability'],a2a_profile='SDK_V1_TEXT')
        started=time.monotonic()
        try:
            accepted=adapter.run(session)
            if accepted['actuationAuthorized'] is not False or accepted['completionVerified'] is not False:raise ValueError('Advisory task escalated authority')
            result={'role':row['role'],'result':'PASS','status':accepted['status'],'taskId':session.task['taskId'],'replySHA256':accepted['replySHA256'],'wire':accepted.get('transport'), 'elapsedSeconds':round(time.monotonic()-started,3)}
            captured['accepted']=accepted
        except Exception as error:
            result={'role':row['role'],'result':'FAIL','taskId':session.task['taskId'],'errorType':type(error).__name__,'error':str(error),'elapsedSeconds':round(time.monotonic()-started,3)}
        write_private(output/(row['role']+'-raw.json'),captured);results.append(result)
        print(json.dumps(result),flush=True)
    summary={'kind':'LIVE_A2A_MODEL_ADVISORY_EXECUTION_NOT_CERTIFICATION','results':results,'selectedRole':selected_role,'passed':len(results)==len(rows) and all(r['result']=='PASS' for r in results),'model':'nemotron-3-nano:4b-mlx','a2aProfile':'SDK_V1_TEXT','actuationAuthorized':False,'certificationComplete':False,'domainAdmission':False}
    write_private(output/'summary.json',summary);return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['register','exercise'])
    p.add_argument('--base');p.add_argument('--pin');p.add_argument('--binding-file',type=Path);p.add_argument('--material',type=Path,required=True)
    p.add_argument('--role',choices=sorted(ROLES),help='Fresh single-role assessment; never resumes a consumed task')
    p.add_argument('--ci',type=Path,required=True);p.add_argument('--roles',type=Path,default=DOMAIN/'agent-candidates/energy-advisory/roles.json');p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();import sys;sys.path.insert(0,str(a.ci/'scripts/lib'));from tls_front import upstream_context
    context=upstream_context(private_json(a.material))
    if a.operation=='register':
        if not a.base or not a.pin:p.error('--base and --pin required')
        value=register(a.base,context,a.pin,a.roles,a.output)
    else:
        if a.binding_file is None:p.error('--binding-file required')
        value=exercise(a.binding_file,a.roles,context,a.output,a.role)
    print(json.dumps({k:v for k,v in value.items() if k not in ('bindings','results')},indent=2));return 0 if value.get('passed',True) else 1

if __name__=='__main__':raise SystemExit(main())
