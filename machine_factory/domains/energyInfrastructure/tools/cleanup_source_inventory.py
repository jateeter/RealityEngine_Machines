"""Frozen required Source inventory and signed-assertion checks; never retirement."""
from copy import deepcopy
import hashlib,json,os,re
from pathlib import Path
from durable_storage import ROOT
from operating_service import contract
from specialist_behaviors import canonical,digest
from specialist_certification import verify_envelope

MEMBERS=('cpp','lsp','scala','rust','go')
SOURCE_FILES={'cpp':'tools/native_observation_core.cpp','lsp':'tools/voter_bridge/worker.lisp','scala':'tools/voter_bridge/Worker.scala','rust':'tools/follower_worker/worker.rs','go':'tools/follower_worker/worker.go'}
HASH=re.compile('[0-9a-f]{64}\\Z')
BINDING={'runtimeInstanceSHA256','connectorId','endpointIdentity'}
PAYLOAD={'kind','connectorId','endpointIdentity','inventorySHA256','challengeSHA256','scope','member','sourceId','runtimeInstanceSHA256','observedAtMs','expiresAtMs','sourceAbsent','ownedSubscriptionClosed','readbackEvidenceSHA256','actuationAuthorized'}


def _hash(value):
    if not isinstance(value,str) or not HASH.fullmatch(value):raise ValueError('Exact SHA256 identity required')
    return value


def profile():
    path=ROOT/'assets/r06-cleanup-inventory-profile.json';raw=path.read_bytes();p=json.loads(raw)
    if p['kind']!='TEST_ONLY_AC01_REQUIRED_CLEANUP_INVENTORY_PROFILE' or tuple(x['member'] for x in p['requiredNativeMembers'])!=MEMBERS or p['externalDiscovery']!='PENDING_ACCOUNTABLE_SCOPE_INVENTORY' or p['controlAction']!='DENY' or p['domainAdmission'] is not False:raise ValueError('Reviewed fixed cleanup inventory profile required')
    if p.get('domain')!='energy-infrastructure' or type(p.get('maxReceiptAgeMs')) is not int or p['maxReceiptAgeMs']!=30000:raise ValueError('Pinned cleanup scope/freshness profile required')
    for entry in p['requiredNativeMembers']:
        expected='OPERATING_PREFIX_PLUS_WRITER_REVISION_12' if entry['member']=='cpp' else 'energy.source'
        if set(entry)!={'member','sourceId','sourceFile'} or entry['sourceFile']!=SOURCE_FILES[entry['member']] or entry['sourceId']!=expected:raise ValueError('Known native Source creation sites required')
    return p,hashlib.sha256(raw).hexdigest()


def build_inventory(scope,bindings):
    _hash(scope)
    if not isinstance(bindings,dict) or set(bindings)!=set(MEMBERS):raise ValueError('All five original native runtime bindings required; no subset')
    p,pin=profile();resources=[];instances=set()
    for entry in p['requiredNativeMembers']:
        member=entry['member'];binding=bindings[member]
        if not isinstance(binding,dict) or set(binding)!=BINDING:raise ValueError('Exact trusted owner runtime/connector binding required')
        instance=_hash(binding['runtimeInstanceSHA256'])
        if instance in instances:raise ValueError('Distinct original runtime instances required')
        instances.add(instance)
        for field in ['connectorId','endpointIdentity']:
            if not isinstance(binding[field],str) or not 1<=len(binding[field])<=256:raise ValueError('Bounded owner-configured connector/endpoint identity required')
        source=contract()[0]['nativeSourcePrefix']+scope[:12] if member=='cpp' else entry['sourceId']
        resources.append({'member':member,'sourceId':source,**deepcopy(binding),'sourceFile':entry['sourceFile'],'sourceFileSHA256':hashlib.sha256((ROOT/entry['sourceFile']).read_bytes()).hexdigest()})
    return {'kind':'TEST_ONLY_REQUIRED_SOURCE_CLEANUP_INVENTORY','profileSHA256':pin,'scope':scope,'resources':resources,
      'externalDiscovery':'PENDING_ACCOUNTABLE_SCOPE_INVENTORY','inventoryComplete':False,'sharedProviderShutdownAuthorized':False,'controlAction':'DENY','domainAdmission':False}


def validate_inventory(inventory):
    if not isinstance(inventory,dict) or not isinstance(inventory.get('resources'),list) or len(inventory['resources'])!=5:raise ValueError('Complete required native inventory expected')
    rows=inventory['resources']
    if [r['member'] for r in rows]!=list(MEMBERS):raise ValueError('Required inventory members changed/duplicated')
    bindings={r['member']:{key:r[key] for key in BINDING} for r in rows}
    if inventory!=build_inventory(inventory['scope'],bindings):raise ValueError('Frozen inventory changed; no silent source substitution')
    return inventory


def challenge(inventory,now_ms):
    validate_inventory(inventory)
    if type(now_ms) is not int or not 0<=now_ms<=2**53-1:raise ValueError('Trusted challenge time required')
    return {'kind':'TEST_ONLY_SOURCE_CLEANUP_READBACK_CHALLENGE','inventorySHA256':digest(inventory),'issuedAtMs':now_ms,'nonce':os.urandom(32).hex()}


def assess_receipts(inventory,request,receipts,policy,*,now_ms,openssl):
    # Freeze caller/model-owned JSON before signature I/O; never follow later edits.
    frozen=canonical({'inventory':inventory,'request':request,'receipts':receipts,'policy':policy})
    if len(frozen)>1048576:raise ValueError('Bounded cleanup assessment input required')
    data=json.loads(frozen);inventory,request,receipts,policy=(data[k] for k in ['inventory','request','receipts','policy'])
    validate_inventory(inventory);p,_=profile()
    if type(now_ms) is not int or not 0<=now_ms<=2**53-1:raise ValueError('Explicit trusted verifier time required')
    if not isinstance(policy,dict) or policy.get('kind')!='TEST_ONLY_SCOPED_CLEANUP_CONNECTOR_TRUST_POLICY' or not isinstance(policy.get('connectors'),dict):raise ValueError('Owner-supplied connector trust policy required')
    age=policy.get('maxReceiptAgeMs')
    if type(age) is not int or not 1<=age<=p['maxReceiptAgeMs']:raise ValueError('Bounded trusted receipt age required')
    if not isinstance(request,dict) or set(request)!={'kind','inventorySHA256','issuedAtMs','nonce'} or request['kind']!='TEST_ONLY_SOURCE_CLEANUP_READBACK_CHALLENGE' or request['inventorySHA256']!=digest(inventory) or type(request['issuedAtMs']) is not int or not 0<=request['issuedAtMs']<=now_ms or now_ms-request['issuedAtMs']>age:raise ValueError('Fresh exact owner challenge required')
    _hash(request['nonce'])
    if not isinstance(receipts,list) or len(receipts)>64:raise ValueError('Bounded cleanup receipts required')
    required={r['member']:r for r in inventory['resources']};seen=set();verified=[]
    for envelope in receipts:
        if not isinstance(envelope,dict) or not isinstance(envelope.get('payload'),dict):raise ValueError('Exact signed cleanup receipt required')
        body=envelope['payload']
        if set(body)!=PAYLOAD or body['kind']!='TEST_ONLY_SCOPED_SOURCE_ABSENCE_RECEIPT':raise ValueError('Exact scoped cleanup assertion required')
        member=body['member']
        if not isinstance(member,str) or member not in required or member in seen:raise ValueError('Unknown or duplicate required Source receipt')
        row=required[member];binding=policy['connectors'].get(row['connectorId'])
        if not isinstance(binding,dict) or set(binding)!={'enabled','endpointIdentity','members','publicKeyFile','publicKeyFileSHA256'} or binding.get('enabled') is not True or binding.get('endpointIdentity')!=row['endpointIdentity'] or not isinstance(binding.get('members'),list) or any(not isinstance(x,str) or x not in MEMBERS for x in binding['members']) or len(set(binding['members']))!=len(binding['members']) or member not in binding['members']:raise ValueError('Connector endpoint/member not approved by owner policy')
        if any(body[k]!=row[k] for k in ['connectorId','endpointIdentity','sourceId','runtimeInstanceSHA256']) or body['scope']!=inventory['scope'] or body['inventorySHA256']!=digest(inventory) or body['challengeSHA256']!=digest(request):raise ValueError('Original Source/runtime/inventory/challenge join differs')
        key=Path(binding['publicKeyFile']).resolve(strict=True)
        if not key.is_file() or key.stat().st_size>16384 or hashlib.sha256(key.read_bytes()).hexdigest()!=binding['publicKeyFileSHA256']:raise ValueError('Approved connector key pin changed')
        body=verify_envelope(envelope,key,openssl)
        if any(type(body[k]) is not int for k in ['observedAtMs','expiresAtMs']) or not request['issuedAtMs']<=body['observedAtMs']<=now_ms<body['expiresAtMs'] or not 1<=body['expiresAtMs']-body['observedAtMs']<=age or now_ms-body['observedAtMs']>age:raise ValueError('Fresh bounded challenge-correlated receipt required')
        if body['sourceAbsent'] is not True or body['ownedSubscriptionClosed'] is not True or body['actuationAuthorized'] is not False:raise ValueError('Absence/subscription assertion without authority required')
        _hash(body['readbackEvidenceSHA256']);seen.add(member);verified.append({'member':member,'receiptSHA256':digest(envelope),'assertionStatus':'SIGNATURE_VERIFIED_NOT_CONNECTOR_QUALIFICATION'})
    return {'kind':'TEST_ONLY_CLEANUP_INVENTORY_ASSESSMENT','inventorySHA256':digest(inventory),'challengeSHA256':digest(request),
      'verifiedReceipts':verified,'missingRequiredMembers':[x for x in MEMBERS if x not in seen],
      'requiredNativeAssertionsPresent':len(seen)==5,'externalDiscovery':'PENDING_ACCOUNTABLE_SCOPE_INVENTORY',
      'connectorLiveQualification':'NOT_ESTABLISHED_BY_SIGNATURE','inventoryComplete':False,'allSourcesRemoved':False,'dispositionAuthorized':False,
      'serviceScopeStillBlocked':True,'sourceRemovedByAssessor':False,'sharedProviderShutdownAuthorized':False,
      'permissionRestored':False,'domainAdmission':False,'fullAcceptanceCasesRun':0,'controlAction':'DENY'}
