"""Explicit TEST_ONLY faults after real qualification, never replacement decisions."""
import time

AUTHORITY_CASES=('native-lease-expired-before-command','native-owner-revoked-during-use')


def inject_authority_failure(case,core,grant):
    if case not in AUTHORITY_CASES:raise ValueError('Unknown native authority fault')
    if case=='native-lease-expired-before-command':
        started=time.monotonic()
        time.sleep(grant.lease_ms/1000+0.05)
        return {'kind':'ELAPSED_NATIVE_LEASE_BEFORE_FRESH_COMMAND','elapsedMs':(time.monotonic()-started)*1000,
                'leaseMs':grant.lease_ms,'afterQualification':True,'beforeCommandConstruction':True}
    worker=core._members['lsp'].member
    original=worker._owner
    if not callable(original) or not grant.durable_active():raise ValueError('Live bound owner required before revocation')
    evidence={'kind':'DURABLE_ENROLLMENT_REVOCATION_DURING_LISP_OWNER_RPC','ownerChecks':0,
              'afterQualification':True,'duringCommandNativeEvaluation':True,'revocationPerformed':False}
    def revoking_owner():
        evidence['ownerChecks']+=1
        if evidence['ownerChecks']==1:
            evidence['firstOwnerCheckActive']=bool(original())
            if not evidence['firstOwnerCheckActive']:raise ValueError('Owner not active at first native check')
            return True
        if evidence['ownerChecks']==2:
            grant.authority.revoke(grant.enrollment_id,'OWNER_REVOKED')
            evidence['revocationPerformed']=True
            evidence['durableActiveAfterRevocation']=grant.durable_active()
        return original()
    worker._owner=revoking_owner
    return evidence


def validate_authority_trace(report,trace):
    from native_observation_fanout import RequiredNativeFanout
    names=list(report['cases'])
    for case in AUTHORITY_CASES:
        ordinal=names.index(case)+1
        events=[e for e in trace if e.get('nativeScopeSequence')==ordinal and e['method']=='attempt_simulation']
        terminal=events[-3:]
        if [e['member'] for e in terminal]!=['cpp','lsp','scala'] or any('result' not in e for e in terminal):
            raise ValueError('Authority fault lacks actual terminal member decisions')
        results=[RequiredNativeFanout.validate(e['result']) for e in terminal]
        baseline=report['cases'][case]['qualification']['delivery']['nativeResult']['simulationCallbacks']
        if case=='native-lease-expired-before-command':
            if any(r['simulationInvoked'] or r['simulationCallbacks']!=baseline or r['reason']!='SOURCE_OR_LEASE_INVALID' for r in results):
                raise ValueError('Elapsed native lease was not independently denied by every member')
        else:
            if (not results[0]['simulationInvoked'] or results[0]['simulationCallbacks']!=baseline+1
                    or any(r['simulationInvoked'] or r['simulationCallbacks']!=baseline or r['reason']!='OWNER_INVALID_AT_USE' for r in results[1:])):
                raise ValueError('Durable authority loss lacks the expected partial native decision boundary')
    return {'nativeLeaseExpiry':'THREE_MEMBER_DENIAL','durableRevocation':'PARTIAL_NATIVE_CALLBACK_NO_PLANT_EFFECT'}
