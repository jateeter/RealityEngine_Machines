"""Transport-neutral specialist tasks; model results never confer authority.

The embedding service supplies authenticated agent identity and trusted evidence.
A2A/MCP adapters must retain these task/revision boundaries, not infer identity
from model output. This module contains no device or signing credentials.
"""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
import time
import uuid

ROLES = {
    'operations-analyst': ('assess',),
    'dispatch-planner': ('propose-storage-dispatch',),
    'assurance-analyst': ('explain-readback',),
}
ID = re.compile(r'[A-Za-z0-9_.:-]{1,160}\Z')
HASH = re.compile(r'[0-9a-f]{64}\Z')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):return hashlib.sha256(canonical(value)).hexdigest()


def decimal(value):
    if not isinstance(value, str) or len(value)>32:raise ValueError('Exact bounded decimal required')
    try:result=Decimal(value)
    except InvalidOperation:raise ValueError('Invalid decimal')
    if not result.is_finite():raise ValueError('Finite decimal required')
    return result


def decode(raw):
    if not isinstance(raw,str) or len(raw.encode())>8192:raise ValueError('Bounded JSON reply required')
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate JSON member')
            result[key]=value
        return result
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    except (RecursionError,TypeError):raise ValueError('Invalid bounded JSON reply')


class SpecialistSession:
    def __init__(self,role,principal,evidence,*,clock_ms=None,lifetime_ms=120000):
        if role not in ROLES or not isinstance(principal,str) or not ID.fullmatch(principal):raise ValueError('Explicit trusted specialist binding required')
        if type(lifetime_ms) is not int or not 1<=lifetime_ms<=120000:raise ValueError('Bounded task lifetime required')
        self.clock=clock_ms or (lambda:int(time.time()*1000));self.created=self.clock()
        if len(canonical(evidence))>32768:raise ValueError('Bounded trusted evidence required')
        self.role=role;self.principal=principal;self.evidence=deepcopy(evidence);self.consumed=False
        self.task={'taskId':str(uuid.uuid4()),'role':role,'principal':principal,'evidenceSHA256':digest(evidence),
                   'expiresAtMs':self.created+lifetime_ms,'operation':ROLES[role][0]}

    def request(self):
        return {'task':deepcopy(self.task),'evidence':deepcopy(self.evidence),
                'authority':'ADVISORY_ONLY_NO_APPROVAL_EXECUTION_OR_COMPLETION_AUTHORITY',
                'responseContract':{'taskId':self.task['taskId'],'evidenceSHA256':self.task['evidenceSHA256'],
                                    'result':self.result_schema()}}

    def result_schema(self):
        if self.role=='dispatch-planner':return {'assetId':'<allowed asset>','operation':'dispatch_kw','value':'<exact decimal kW>','unit':'kW'}
        return {'summary':'<bounded explanation>','evidenceRefs':['<trusted evidence reference>']}

    def accept(self,raw,authenticated_principal):
        # A single response attempt consumes the task, including malformed data.
        if self.consumed:raise ValueError('Consumed task; no replay or automatic retry')
        self.consumed=True
        now=self.clock()
        if authenticated_principal!=self.principal or not self.created<=now<self.task['expiresAtMs']:raise ValueError('Peer or task lifetime differs')
        value=decode(raw)
        if not isinstance(value,dict) or set(value)!={'taskId','evidenceSHA256','result'}:raise ValueError('Exact correlated reply required')
        if value['taskId']!=self.task['taskId'] or value['evidenceSHA256']!=self.task['evidenceSHA256']:raise ValueError('Task/evidence revision differs')
        result=value['result']
        if not isinstance(result,dict):raise ValueError('Typed result required')
        if self.role=='dispatch-planner':
            if set(result)!={'assetId','operation','value','unit'} or result['operation']!='dispatch_kw' or result['unit']!='kW':raise ValueError('Storage proposal scope differs')
            if result['assetId'] not in self.evidence['allowedAssets']:raise ValueError('Unassigned asset')
            limits=self.evidence['allowedAssets'][result['assetId']]
            if not decimal(limits['minimumKw'])<=decimal(result['value'])<=decimal(limits['maximumKw']):raise ValueError('Proposal exceeds trusted envelope')
        else:
            if (set(result)!={'summary','evidenceRefs'} or not isinstance(result['summary'],str)
                    or not 1<=len(result['summary'])<=2048 or not isinstance(result['evidenceRefs'],list)
                    or not 1<=len(result['evidenceRefs'])<=16
                    or any(not isinstance(ref,str) or ref not in self.evidence['evidenceRefs'] for ref in result['evidenceRefs'])):
                raise ValueError('Explanation lacks scoped evidence')
        return {'status':'ADVISORY_REQUIRES_INDEPENDENT_VALIDATION','task':deepcopy(self.task),
                'result':deepcopy(result),'replySHA256':digest(value),'actuationAuthorized':False,
                'completionVerified':False}


def validate_live_binding(binding):
    required={'role','principal','capabilitySHA256','adapter','endpointIdentitySHA256'}
    if not isinstance(binding,dict) or set(binding)!=required:raise ValueError('Exact operator-owned binding required')
    if binding['role'] not in ROLES or not isinstance(binding['principal'],str) or not ID.fullmatch(binding['principal']):raise ValueError('Unknown role/principal')
    if binding['adapter'] not in ('MCP','A2A','LOCAL_OPENCLAW'):raise ValueError('Explicit supported integration required')
    if any(not isinstance(binding[k],str) or not HASH.fullmatch(binding[k]) for k in ('capabilitySHA256','endpointIdentitySHA256')):raise ValueError('Pinned capability and endpoint identity required')
    return deepcopy(binding)
