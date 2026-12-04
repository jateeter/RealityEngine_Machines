"""Explicit post-qualification native follower faults, never substituted answers."""
import hashlib,time
from observation_inbox import encode
from run_voter_core_parity import cases
from native_observation_fanout import RequiredNativeFanout,FIELDS
from role_separated_native import VOTERS,FOLLOWERS
from held_command_faults import HELD_CASES
FOLLOWER_CASES=('native-follower-loss','native-follower-divergence')

def inject(case,core):
    if case=='native-follower-loss':
        process=core._followers['rust']._process
        if process.poll() is not None:raise ValueError('Rust follower unavailable before declared fault')
        pid=process.pid;process.kill();status=process.wait(timeout=5)
        return {'kind':'TASK_OWNED_RUST_FOLLOWER_TERMINATION','pid':pid,'exitCode':status,'afterQualification':True,'beforeCommandConstruction':True}
    if case=='native-follower-divergence':
        frame=next(r['input'] for r in cases('validity') if r['id']=='hold')
        result=RequiredNativeFanout.validate(core._followers['go'].deliver(frame,int(time.time()*1000),10,30000))
        if not result['ingested'] or result['simulationInvoked'] or result['reason']!='CURRENT_FRAME_NOT_ELIGIBLE':raise ValueError('Native Go mutation did not establish held state')
        return {'kind':'TEST_ONLY_DIRECT_NATIVE_GO_STATE_MUTATION','afterQualification':True,'beforeCommandConstruction':True,
                'signedObservation':False,'inputSHA256':hashlib.sha256(encode(frame).encode()).hexdigest(),'nativeResult':result}
    raise ValueError('Unknown follower fault')

def validate_audits(report,audits,*,voter_refusal_cases=(),qualification_only_cases=()):
    if voter_refusal_cases not in [(),('native-owner-revoked-during-use',)] or not set(voter_refusal_cases)<=set(audits):
        raise ValueError('Explicit owner-revocation audit scope required')
    if qualification_only_cases not in [(),('cross-scope-command-capability',)] or not set(qualification_only_cases)<=set(audits):raise ValueError('Explicit cross-scope audit required')
    if set(audits)!=set(report['cases']):raise ValueError('Per-case role coverage mismatch')
    for name,events in audits.items():
        if len(events)<(4 if name in qualification_only_cases else 5):raise ValueError('Incomplete native role history')
        for event in events:
            if event['voters']!=list(VOTERS) or event['followers']!=list(FOLLOWERS) or event['followersVote'] is not False:
                raise ValueError('Native roles changed')
        if name in HELD_CASES:
            if any(e['result']!='AGREES' for e in events[:-1]) or events[-1]['result']!='REFUSED':raise ValueError('Held native fault must retain prior role agreement')
            continue
        if name in voter_refusal_cases:
            final=events[-1]
            if (any(e['result']!='AGREES' for e in events[:-1]) or final['result']!='REFUSED'
                    or final['voterDecision'] is not None or final['followerResults']):
                raise ValueError('Voter refusal must precede every follower comparison')
            continue
        if name not in FOLLOWER_CASES:
            if any(e['result']!='AGREES' for e in events):raise ValueError('Unexpected native role comparison failure')
            continue
        last=events[-1];decision=last['voterDecision']
        if last['result']!='REFUSED' or not decision or decision['requiredMembers']!=list(VOTERS) or set(decision['memberResults'])!=set(VOTERS):raise ValueError('Missing original three-voter result at follower refusal')
        common=RequiredNativeFanout.validate({k:decision[k] for k in FIELDS})
        if not common['simulationInvoked'] or any(RequiredNativeFanout.validate(v)!=common for v in decision['memberResults'].values()):raise ValueError('Follower fault must retain three-voter agreement')
        if name=='native-follower-loss':
            if last['followerResults']:raise ValueError('Missing first follower must stop further comparison')
        else:
            followers=last['followerResults']
            if set(followers)!=set(FOLLOWERS) or RequiredNativeFanout.validate(followers['rust'])!=common or followers['go']['simulationInvoked'] is not False or followers['go']['simulationCallbacks']!=common['simulationCallbacks']-1:
                raise ValueError('Actual differing follower result missing')
            RequiredNativeFanout.validate(followers['go'])
    return {'voterDecisionPreserved':True,'followersVote':False,'failureCases':list(FOLLOWER_CASES)}
