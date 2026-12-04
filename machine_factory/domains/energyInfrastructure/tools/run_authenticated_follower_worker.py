#!/usr/bin/env python3
"""TEST_ONLY signed mTLS observation owner to one native follower and C++ reference."""
import json
from run_follower_classifier import parser,output
from build_follower_worker import build
from follower_tls_worker import FollowerTlsWorker
from prepared_storage_adapter import source_snapshot
from run_authenticated_voter_workers import run
from pathlib import Path
from observation_inbox import ROOT
if __name__=='__main__':
    p=parser();p.add_argument('--worker',choices=['go','rust'],required=True)
    for name in ['ci-root','localai-root']:p.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    a=p.parse_args();roots=[ROOT.parents[2],a.cpp_root,a.lsp_root,a.scala_root,a.rust_root,a.go_root,a.ci_root,a.localai_root]
    if a.work_dir.exists() or any(a.work_dir.is_relative_to(root) for root in roots):raise ValueError('New external private work directory required')
    pins=source_snapshot()
    result=run(a.cpp_root,a.lsp_root,a.scala_root,a.ci_root,a.localai_root,a.scala_compiler,a.scala_library,a.scala_reflect,
        a.scala_dependencies,a.scala_pe_uuid,a.quicklisp,a.work_dir,worker_names=(a.worker,),worker_builder=lambda w:build(a,w),worker_type=FollowerTlsWorker)
    if source_snapshot()!=pins:raise ValueError('Source package changed during authenticated worker execution')
    repo=getattr(a,a.worker+'_root');commit=result['buildProvenance']['followerBuild']['commit']
    if output(['git','-C',str(repo),'rev-parse','HEAD'])!=commit or output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Original follower checkout changed during authenticated probe')
    result['callbacksPerReferenceMember']=result.pop('callbacksPerVoter')
    result.update({'authenticatedFollowerIngress':'BOUNDED_CPP_REFERENCE','fullFollowerControlParity':'NOT_RUN','machinesCommit':output(['git','-C',str(ROOT),'rev-parse','HEAD']),'sourcePins':pins,'domainAdmission':False})
    (a.work_dir/'authenticated-report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'result':result['result'],'members':result['referenceMembers'],'negativeProbes':len(result['negativeProbes'])}))
