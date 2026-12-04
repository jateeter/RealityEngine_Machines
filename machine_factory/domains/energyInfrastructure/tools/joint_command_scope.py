"""TEST_ONLY cross-writer capability replay; never expose or reissue the token."""
import hashlib,json
from native_observation_fanout import RequiredNativeFanout
from role_separated_native import VOTERS,FOLLOWERS
CROSS_SCOPE_CASE='cross-scope-command-capability'
def commitment(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def remember(gateway,grant,intent):
    if not intent or intent['state']!='ACKNOWLEDGED':raise ValueError('Prior acknowledged command required')
    capability=json.loads(json.dumps(gateway.capability()))
    return {'capability':capability,'writerRevision':grant.revision(),'commitment':commitment(capability)}
def borrow(prior,gateway,grant):
    own=gateway.capability()
    if not prior or prior['writerRevision']==grant.revision() or prior['commitment']!=commitment(prior['capability']) or prior['capability']['token']==own['token']:
        raise ValueError('Distinct prior writer capability required')
    return json.loads(json.dumps(prior['capability'])),{'kind':'TEST_ONLY_PRIOR_ACKNOWLEDGED_WRITER_CAPABILITY',
        'originCase':'healthy','sourceWriterRevision':prior['writerRevision'],'targetWriterRevision':grant.revision(),
        'sourceCapabilitySHA256':prior['commitment'],'targetCapabilitySHA256':commitment(own),'tokenDisclosed':False}
def validate_cross_scope(report,trace,audits):
    outcome=report['cases'][CROSS_SCOPE_CASE];healthy=report['cases']['healthy'];injection=outcome['injection']
    if (healthy['intent']!='ACKNOWLEDGED' or healthy['adapterCalls']!=1 or healthy['commandReplay']!='REFUSED' or injection['originCase']!='healthy'
            or healthy['writerRevision']!=healthy['qualification']['delivery']['grantRevision']
            or injection['targetWriterRevision']!=outcome['qualification']['delivery']['grantRevision']
            or injection['sourceWriterRevision']!=healthy['writerRevision']
            or injection['sourceCapabilitySHA256']!=healthy['capabilitySHA256']
            or injection['sourceWriterRevision']==injection['targetWriterRevision']
            or injection['sourceCapabilitySHA256']==injection['targetCapabilitySHA256'] or injection['tokenDisclosed'] is not False):
        raise ValueError('Cross-writer capability origin is not independently bound')
    if (outcome['adapterCalls']!=0 or outcome['sensorReads']!=0 or outcome['intent']!='NOT_RESERVED'
            or outcome['intentSnapshot'] is not None or not outcome['plantUnchanged'] or outcome['fanoutRevoked']
            or not outcome['durableOwnerActive'] or outcome['capabilityReplay']!='REFUSED' or outcome['ownCapabilityAfterRefusal']!='REFUSED'):
        raise ValueError('Cross-scope refusal changed owner, intent or plant')
    ordinal=list(report['cases']).index(CROSS_SCOPE_CASE)+1
    events=[e for e in trace if e.get('nativeScopeSequence')==ordinal]
    expected=[(method,member) for method in ('attempt_simulation','deliver','attempt_simulation','deliver') for member in VOTERS+FOLLOWERS]
    if [(e['method'],e['member']) for e in events]!=expected:
        raise ValueError('Cross-scope capability must stop before command native evaluation')
    for index,event in enumerate(events):
        result=RequiredNativeFanout.validate(event['result']);phase=index//5
        if (result['simulationCallbacks']!=[0,1,1,2][phase]
                or result['simulationInvoked'] is not (phase in (1,3)) or result['ingested'] is not (phase in (1,3))):
            raise ValueError('Cross-scope target lacks cold/expiry/fresh native qualification evidence')
    history=audits[CROSS_SCOPE_CASE]
    if len(history)!=4 or [e['method'] for e in history]!=['attempt_simulation','deliver','attempt_simulation','deliver'] or any(e['result']!='AGREES' or e['followersVote'] is not False for e in history):
        raise ValueError('Cross-scope capability added or promoted a native comparison')
    return {'crossScopeCapability':'REFUSED_BEFORE_INTENT_OR_NATIVE_COMMAND','tokenDisclosed':False,'followersVote':False}
