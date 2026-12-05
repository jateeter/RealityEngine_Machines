#!/usr/bin/env python3
"""Isolated shared simulated plant: three native voters and two non-voting followers."""
import json,os
from observation_inbox import ROOT
from prepared_storage_adapter import source_snapshot
from run_authenticated_joint import arguments,check_work,check_followers
from build_role_workers import build,worker_type
from run_native_protection_peer import run
from run_shared_voter_control import TracedNativeMember
from native_observation_core import NativeObservationCore
from native_observation_fanout import RequiredNativeFanout
from role_separated_native import RoleSeparatedNative,VOTERS,FOLLOWERS
from role_failure_revocation import revoke_role_scope
from shared_follower_faults import FOLLOWER_CASES,inject,validate_audits
from shared_control_failures import inject_authority_failure
from joint_authority_faults import JOINT_AUTHORITY_CASES,JOINT_EXTRA_CASES,validate_joint_authority
from joint_command_scope import CROSS_SCOPE_CASE,validate_cross_scope
from held_command_faults import HELD_CASES,inject_held_loss,validate_held
from known_rollback_recovery import validate_recovery
from process_reconciliation import run_reconciliation
from process_crash_boundaries import run_crash_boundaries
from restarted_owner_qualification import run_restart_qualification
from restarted_continuation import run_continuation
from native_continuation_crashes import run_native_crashes
from continuation_refusals import run_refusals
from continuation_refusal_recoveries import run_recoveries
from run_sunspec_peer_probe import context
from run_voter_core_parity import output,manifest

def execute(args):
    check_work(args);work=args.work_dir;work.mkdir(mode=0o700);pins=source_snapshot()
    repos={'cpp':args.cpp_root,'lsp':args.lsp_root,'scala':args.scala_root};before={k:manifest(p) for k,p in repos.items()}
    commands,provenance=build(args,work/'build');groups=[];grants=[];trace=[];transports=[]
    def factory(library,grant,directory,pki,tls,profile):
        ordinal=len(groups)+1
        if ordinal==1:
            pki.issue('native-owner','server',[],['127.0.0.1'],None)
            for name in ('lsp','scala','rust','go'):pki.issue(name,'client',[],[],None)
        owner=pki.paths('native-owner');members={'cpp':TracedNativeMember('cpp',NativeObservationCore(library,grant),trace,ordinal)}
        try:
            for name in ('lsp','scala','rust','go'):
                material=pki.paths(name);env={**os.environ,'RE_FREE_PORTS':'true',
                    'RE_TLS_CERT':str(material['cert']),'RE_TLS_KEY':str(material['key']),'RE_TLS_CA':str(material['ca']),'RE_TLS_CRL':str(material['crl']),
                    'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'}
                actual=worker_type(name,grant,owner,material,context(tls,owner,True),profile,
                    directory/('native-'+name+'-'+str(ordinal)),commands[name],env,control_fence=True)
                members[name]=TracedNativeMember(name,actual,trace,ordinal);transports.append(actual.transport)
            voting=RequiredNativeFanout(VOTERS,{k:members[k] for k in VOTERS},scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
            group=RoleSeparatedNative(voting,{k:members[k] for k in FOLLOWERS},lambda:revoke_role_scope(grant))
            groups.append(group);grants.append(grant);return group
        except BaseException:
            for member in members.values():member.close()
            raise
    def fault(case,core):
        if case in HELD_CASES:return inject_held_loss(case,core,grants[-1])
        if case in FOLLOWER_CASES:return inject(case,core)
        if case in JOINT_AUTHORITY_CASES:return inject_authority_failure(case,core,grants[-1])
        return None
    try:
        report=run(args.cpp_root,args.ci_root,args.localai_root,initialized=True,output=work/'run',shared_stream=True,
            core_factory=factory,extra_cases=JOINT_EXTRA_CASES,before_dispatch=fault,warmup_qualification=True,isolated_native_scopes=True)
    finally:
        (work/'native-decision-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
        (work/'role-audit.json').write_text(json.dumps([g.audit for g in groups],indent=2)+'\n')
        for group in groups:group.close()
    if source_snapshot()!=pins or before!={k:manifest(p) for k,p in repos.items()}:raise ValueError('Sources changed during shared joint control')
    for k,p in repos.items():
        if output(['git','-C',str(p),'rev-parse','HEAD'])!=provenance['voters']['gatePrerequisite']['voterCommits'][k]:raise ValueError('Voter checkout changed')
    check_followers(args,provenance)
    if len(groups)!=len(report['cases']):raise ValueError('Fresh native scope coverage mismatch')
    audits={case:groups[i].audit for i,case in enumerate(report['cases'])};validation=validate_audits(report,audits,voter_refusal_cases=(JOINT_AUTHORITY_CASES[1],),qualification_only_cases=(CROSS_SCOPE_CASE,))
    report.update({'kind':'TEST_ONLY_ROLE_SEPARATED_SHARED_PLANT_CONTROL','voters':list(VOTERS),'followers':list(FOLLOWERS),
        'followersVote':False,'workerBuild':provenance,'workerTransports':transports,'roleAuditByCase':audits,
        'roleValidation':validation,'authorityValidation':validate_joint_authority(report,trace,audits),'scopeValidation':validate_cross_scope(report,trace,audits),'heldValidation':validate_held(report,trace,audits),'recoveryValidation':validate_recovery(report,trace,audits),'nativeDecisionTrace':trace,'freshNativeScopesPerScenario':len(groups),
        'isolatedWriterScopesPerScenario':True,'followerParity':'BOUNDED_SHARED_SIMULATED_COMMAND_PROFILE','deployedQuorumQualified':False})
    report['processReconciliation']=run_reconciliation(report,work/'run',work/'process-reconciliation')
    report['processCrashBoundaries']=run_crash_boundaries(work/'process-crashes')
    report['restartedOwnerQualification']=run_restart_qualification(report,work/'run',work/'restarted-owner',commands,args)
    report['nativeContinuationCrashes']=run_native_crashes(report,work/'run',work/'native-continuation-crashes',commands,args)
    report['continuationRefusals']=run_refusals(report,work/'run',work/'continuation-refusals',commands,args)
    report['continuationRefusalRecoveries']=run_recoveries(report,work/'run',work/'continuation-refusals',work/'refusal-recoveries',commands,args)
    from recovery_protection_faults import run_faults
    report['recoveryProtectionFaults']=run_faults(report,work/'run',work/'recovery-protection-faults',commands,args)
    report['restartedContinuation']=run_continuation(report,work/'run',work/'restarted-continuation',commands,args)
    if source_snapshot()!=pins:raise ValueError('Source changed during fresh-process recovery probes')
    (work/'joint-plant-report.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    r=execute(arguments().parse_args());print(json.dumps({'result':r['result'],'cases':list(r['cases']),'followersVote':False,'domainAdmission':False}))
