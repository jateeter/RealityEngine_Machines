"""Explicit held-transaction native owner faults; no substituted native answer."""
from role_failure_revocation import revoke_role_scope
from writer_authority import _EXECUTION_FENCES
from native_observation_fanout import RequiredNativeFanout,FIELDS
from role_separated_native import VOTERS,FOLLOWERS
HELD_CASES=('held-owner-loss-first-voter-check','held-owner-loss-final-voter-check','held-owner-loss-final-follower-check')

def specification(case):
    if case not in HELD_CASES:raise ValueError('Unknown held command fault')
    return {HELD_CASES[0]:('lsp',4,1),HELD_CASES[1]:('lsp',6,2),HELD_CASES[2]:('go',6,2)}[case]

def inject_held_loss(case,core,grant):
    member,trigger,reads=specification(case);worker=core._members[member].member;original=worker._owner
    if not callable(original) or not grant.durable_active():raise ValueError('Live bound native owner required')
    evidence={'kind':'TEST_ONLY_HELD_AUTHORITY_REVOCATION','targetMember':member,'triggerOwnerCheck':trigger,
              'ownerChecks':0,'protectionReadsAtRefusal':reads,'revocationPerformed':False}
    def owner():
        evidence['ownerChecks']+=1
        active=bool(original())
        if evidence['ownerChecks']<=trigger and not active:raise ValueError('Owner expired before declared held fault')
        if evidence['ownerChecks']==trigger:
            authority=grant.authority._authority()
            held=getattr(_EXECUTION_FENCES,'connections',{}).get((str(authority.path),authority.authority_id))
            if held is None or not held.in_transaction:raise ValueError('Held authority transaction required')
            evidence.update({'authorityFenceHeld':True,'heldConnectionInTransaction':True,'activeBeforeRevocation':active})
            revoke_role_scope(grant);evidence['revocationPerformed']=True
            evidence['activeInHeldAfterRevocation']=grant.durable_active()
            return original()
        return active
    worker._owner=owner;return evidence

def validate_held(report,trace,audits):
    for case in HELD_CASES:
        member,trigger,reads=specification(case);outcome=report['cases'][case];fault=outcome['injection']
        if (fault['ownerChecks']!=trigger or fault['targetMember']!=member or not fault['authorityFenceHeld']
                or not fault['heldConnectionInTransaction'] or not fault['activeBeforeRevocation']
                or not fault['revocationPerformed'] or fault['activeInHeldAfterRevocation'] is not False):
            raise ValueError('Declared held native revocation boundary missing')
        if (outcome['adapterCalls']!=1 or outcome['sensorReads']!=reads or outcome['acceptedSensorSequence']!=reads
                or outcome['intent']!='PENDING' or not outcome['plantUnchanged'] or not outcome['fanoutRevoked']
                or outcome['durableOwnerActive'] or outcome['reopenedOwnerActive'] or outcome['breaker']!='CLOSED'
                or outcome['regrant']!='REFUSED' or outcome['capabilityReplay']!='REFUSED'):
            raise ValueError('Held revocation lacks durable rollback and command refusal')
        expected=['BEGIN']+(['CANDIDATE_UPDATED'] if reads==2 else [])+['ROLLED_BACK']
        if [e['event'] for e in outcome['transactionAudit']]!=expected:
            raise ValueError('Held fault did not reach its declared speculative transaction stage')
        if reads==2:
            before,updated=outcome['transactionAudit'][:2]
            if (updated.get('transactionReadbackMatched') is not True
                    or not isinstance(updated.get('candidateSHA256'),str) or len(updated['candidateSHA256'])!=64
                    or updated['candidateSHA256']==before['beforeJournalSHA256']):
                raise ValueError('Actual speculative update readback missing')
        ordinal=list(report['cases']).index(case)+1
        events=[e for e in trace if e.get('nativeScopeSequence')==ordinal and e['method']=='attempt_simulation']
        members=VOTERS+FOLLOWERS if member=='go' else VOTERS
        terminal=events[-len(members):]
        if [e['member'] for e in terminal]!=list(members):raise ValueError('Held native fault stopped at the wrong member boundary')
        baseline=outcome['qualification']['delivery']['nativeResult']['simulationCallbacks']
        results=[RequiredNativeFanout.validate(e['result']) for e in terminal]
        final=audits[case][-1]
        if final['result']!='REFUSED' or final['followersVote'] is not False:raise ValueError('Held fault cannot authorize command use')
        if member=='lsp':
            if (not results[0]['simulationInvoked'] or results[0]['simulationCallbacks']!=baseline+reads+1
                    or any(v['simulationInvoked'] or v['simulationCallbacks']!=baseline+reads or v['reason']!='OWNER_INVALID_AT_USE' for v in results[1:])):
                raise ValueError('Held native voter callback boundary differs')
            if final['voterDecision'] is not None or final['followerResults']:
                raise ValueError('Partial held voter result cannot authorize followers')
        else:
            common=results[0];denied=results[-1]
            if (not common['simulationInvoked'] or common['simulationCallbacks']!=baseline+reads+1
                    or any(value!=common for value in results[:-1]) or denied['simulationInvoked']
                    or denied['simulationCallbacks']!=baseline+reads or denied['reason']!='OWNER_INVALID_AT_USE'):
                raise ValueError('Held follower refusal lost the original voter/Rust agreement')
            decision=final['voterDecision'];followers=final['followerResults']
            if (not decision or decision['requiredMembers']!=list(VOTERS) or set(decision['memberResults'])!=set(VOTERS)
                    or {k:decision[k] for k in FIELDS}!=common
                    or any(RequiredNativeFanout.validate(v)!=common for v in decision['memberResults'].values())
                    or set(followers)!=set(FOLLOWERS) or RequiredNativeFanout.validate(followers['rust'])!=common
                    or RequiredNativeFanout.validate(followers['go'])!=denied):
                raise ValueError('Held follower audit must preserve voting and non-voting roles')
    return {'cases':list(HELD_CASES),'plantRollback':True,'revocationSurvivesReopen':True,'followersVote':False}
