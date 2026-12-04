"""Actual authority-fault evidence for the bounded role-separated plant profile."""
from shared_control_failures import AUTHORITY_CASES
from shared_follower_faults import FOLLOWER_CASES
from role_separated_native import VOTERS,FOLLOWERS
from native_observation_fanout import RequiredNativeFanout
JOINT_AUTHORITY_CASES=AUTHORITY_CASES
from joint_command_scope import CROSS_SCOPE_CASE
from held_command_faults import HELD_CASES
from known_rollback_recovery import RECOVERY_CASE
JOINT_EXTRA_CASES=FOLLOWER_CASES+JOINT_AUTHORITY_CASES+(CROSS_SCOPE_CASE,)+HELD_CASES+(RECOVERY_CASE,)

def validate_joint_authority(report,trace,audits):
    case=AUTHORITY_CASES[0];names=list(report['cases']);ordinal=names.index(case)+1
    events=[e for e in trace if e.get('nativeScopeSequence')==ordinal and e['method']=='attempt_simulation']
    terminal=events[-5:]
    if [e['member'] for e in terminal]!=list(VOTERS+FOLLOWERS) or any('result' not in e for e in terminal):
        raise ValueError('Lease fault requires actual terminal results from all five members')
    baseline=report['cases'][case]['qualification']['delivery']['nativeResult']['simulationCallbacks']
    for event in terminal:
        result=RequiredNativeFanout.validate(event['result'])
        if result['simulationInvoked'] or result['simulationCallbacks']!=baseline or result['reason']!='SOURCE_OR_LEASE_INVALID':
            raise ValueError('Every member must refuse elapsed lease without a new callback')
    final=audits[case][-1]
    if final['result']!='AGREES' or final['followersVote'] is not False or set(final['followerResults'])!=set(FOLLOWERS):
        raise ValueError('Lease denial requires independent non-voting follower agreement')
    outcome=report['cases'][case]
    if outcome['fanoutRevoked'] or not outcome['durableOwnerActive'] or outcome['adapterCalls']!=0 or outcome['intent']!='PENDING':
        raise ValueError('Lease expiry must not be confused with owner revocation or plant dispatch')
    case=AUTHORITY_CASES[1];ordinal=names.index(case)+1
    events=[e for e in trace if e.get('nativeScopeSequence')==ordinal and e['method']=='attempt_simulation']
    terminal=events[-3:]
    if [e['member'] for e in terminal]!=list(VOTERS) or any('result' not in e for e in terminal):
        raise ValueError('Owner revocation must stop at the three-voter boundary')
    baseline=report['cases'][case]['qualification']['delivery']['nativeResult']['simulationCallbacks']
    results=[RequiredNativeFanout.validate(e['result']) for e in terminal]
    if (not results[0]['simulationInvoked'] or results[0]['simulationCallbacks']!=baseline+1
            or any(v['simulationInvoked'] or v['simulationCallbacks']!=baseline or v['reason']!='OWNER_INVALID_AT_USE' for v in results[1:])):
        raise ValueError('Actual partial native callback boundary missing')
    final=audits[case][-1]
    if final['result']!='REFUSED' or final['voterDecision'] is not None or final['followerResults'] or final['followersVote'] is not False:
        raise ValueError('Partial voter result cannot authorize followers')
    outcome=report['cases'][case]
    if not outcome['fanoutRevoked'] or outcome['durableOwnerActive'] or outcome['adapterCalls']!=0 or outcome['intent']!='PENDING' or outcome['regrant']!='REFUSED':
        raise ValueError('Owner revocation lacks durable plant/command refusal')
    return {'nativeLeaseExpiry':'FIVE_MEMBER_DENIAL','durableRevocation':'PARTIAL_VOTER_CALLBACK_FOLLOWERS_NOT_CALLED_NO_PLANT_EFFECT','followersVote':False}
