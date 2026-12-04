#!/usr/bin/env python3
"""TEST_ONLY signed observation to three native voters and two non-voting followers."""
import json
from pathlib import Path
from observation_inbox import ROOT
from prepared_storage_adapter import source_snapshot
from run_follower_classifier import parser,output
from run_authenticated_voter_workers import run
from build_role_workers import build,worker_type
from role_separated_native import RoleSeparatedNative,VOTERS,FOLLOWERS
from native_observation_fanout import RequiredNativeFanout

def arguments():
    p=parser()
    for name in ['ci-root','localai-root']:p.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    return p

def check_work(args):
    roots=[ROOT.parents[2],args.cpp_root,args.lsp_root,args.scala_root,args.rust_root,args.go_root,args.ci_root,args.localai_root]
    if args.work_dir.exists() or any(args.work_dir.is_relative_to(root) for root in roots):raise ValueError('New private work outside sources required')

def check_followers(args,provenance):
    for name in FOLLOWERS:
        repo=getattr(args,name+'_root');commit=provenance['followers'][name]['followerBuild']['commit']
        if output(['git','-C',str(repo),'rev-parse','HEAD'])!=commit or output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Original follower checkout changed')

def execute(args):
    check_work(args);pins=source_snapshot();groups=[]
    def factory(cores,grant):
        voters=RequiredNativeFanout(VOTERS,{k:cores[k] for k in VOTERS},scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
        core=RoleSeparatedNative(voters,{k:cores[k] for k in FOLLOWERS},lambda:grant.authority.revoke(grant.enrollment_id,'INGRESS_FAILURE'))
        groups.append(core);return core
    try:
        result=run(args.cpp_root,args.lsp_root,args.scala_root,args.ci_root,args.localai_root,args.scala_compiler,args.scala_library,
            args.scala_reflect,args.scala_dependencies,args.scala_pe_uuid,args.quicklisp,args.work_dir,
            worker_names=('lsp','scala','rust','go'),worker_builder=lambda w:build(args,w),worker_type=worker_type,group_factory=factory)
    finally:
        for group in groups:group.close()
    if source_snapshot()!=pins:raise ValueError('Source package changed during joint authenticated probe')
    check_followers(args,result['buildProvenance'])
    if len(groups)!=1 or len(groups[0].audit)!=7 or any(e['result']!='AGREES' for e in groups[0].audit):raise ValueError('Joint authenticated role coverage mismatch')
    result['callbacksPerNativeMember']=result.pop('callbacksPerVoter')
    result.update({'kind':'TEST_ONLY_ROLE_SEPARATED_AUTHENTICATED_OBSERVATIONS','roleAudit':groups[0].audit,
        'voters':list(VOTERS),'followers':list(FOLLOWERS),'followersVote':False,'threeVoterAuthenticatedComparison':'BOUNDED_JOINT_OBSERVATION_PROFILE',
        'followerParity':'BOUNDED_AUTHENTICATED_OBSERVATION_PROFILE','sharedPlantCommandComparison':'NOT_RUN',
        'machinesCommit':output(['git','-C',str(ROOT),'rev-parse','HEAD']),'sourcePins':pins,'domainAdmission':False})
    (args.work_dir/'joint-report.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':
    r=execute(arguments().parse_args());print(json.dumps({'result':r['result'],'voters':r['voters'],'followers':r['followers'],'negativeProbes':len(r['negativeProbes'])}))
