"""Actual authority-fault evidence for the bounded role-separated plant profile."""
from shared_control_failures import AUTHORITY_CASES
from shared_follower_faults import FOLLOWER_CASES
from role_separated_native import VOTERS,FOLLOWERS
from native_observation_fanout import RequiredNativeFanout
JOINT_AUTHORITY_CASES=(AUTHORITY_CASES[0],)
JOINT_EXTRA_CASES=FOLLOWER_CASES+JOINT_AUTHORITY_CASES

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
    return {'nativeLeaseExpiry':'FIVE_MEMBER_DENIAL','followersVote':False}
