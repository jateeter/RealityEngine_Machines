"""Static transaction-order audit; execution of fault windows is separate."""
import ast,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def call_name(n):
    if isinstance(n,ast.Name):return n.id
    if isinstance(n,ast.Attribute):return call_name(n.value)+'.'+n.attr
    return ''

def calls(path,function):
    tree=ast.parse(path.read_text());node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==function)
    return {name:min((n.lineno,n.col_offset) for n in ast.walk(node) if isinstance(n,ast.Call) and call_name(n.func)==name)
            for name in {call_name(n.func) for n in ast.walk(node) if isinstance(n,ast.Call)}}

def audit(root=ROOT):
    owner='tools/restarted_owner_qualification.py';prepare='tools/restarted_continuation.py'
    o=calls(root/owner,'owner');p=calls(root/prepare,'prepare_owner')
    order=['OperatingServiceSession','prepare_owner','service.begin','complete_owner','service.complete','service.retire']
    if [o[n] for n in order]!=sorted(o[n] for n in order):raise ValueError('Owner lifecycle order changed; remap fault windows')
    if not p['prepare_profile']<p['adapter.prepare']<p['CommandIntentStore.create']:raise ValueError('Utility/preparation/intent order changed')
    rows=[]
    descriptions=[('REMAP_CURRENT_ORDER','Service PROVISIONED precedes utility consumption; test consumed utility before preparation/action.'),
      ('REACHABLE','Service PROVISIONED before active Source/action begin; distinguish pre-intake and post-intake states.'),
      ('REACHABLE','ACTION_PENDING before intent reservation.'),('REACHABLE','PENDING intent before plant commit.'),
      ('REACHABLE','Plant commit before intent ACK.'),('REACHABLE','Intent ACK before service ACK.'),
      ('REACHABLE','Service ACK before Source expiry/removal.'),('REACHABLE','Source removal before durable RETIRED.'),
      ('REACHABLE','Lease expiry/revocation around begin/commit.'),('REACHABLE','Restart with unfinished service and a new explicitly enrolled writer; must block action.')]
    for i,(status,text) in enumerate(descriptions,1):rows.append({'id':f'R06-F{i:02d}','applicability':status,'actualWindow':text,'executionStatus':'NOT_EXECUTED_BY_STATIC_AUDIT'})
    names=[owner,prepare,'tools/ac01_dispatch.py','tools/ac01_utility_source.py','tools/operating_service.py','tools/scoped_simulation_command.py']
    return {'kind':'R06_STATIC_ORDER_AUDIT_NOT_RECOVERY_QUALIFICATION','ownerCallLocations':{n:o[n] for n in order},'preparationCallLocations':{n:p[n] for n in ['prepare_profile','adapter.prepare','CommandIntentStore.create']},'sourceSHA256':{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in names},'windows':rows,'allWindowsQualified':False,'automaticRetryAllowed':False,'domainAdmission':False}
if __name__=='__main__':
    import json
    print(json.dumps(audit(),indent=2))
