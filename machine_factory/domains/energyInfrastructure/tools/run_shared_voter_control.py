#!/usr/bin/env python3
"""Isolated three-runtime shared plant control/accounting; followers not run."""
import argparse
import json
import os
from pathlib import Path
from build_voter_workers import build
from native_observation_core import NativeObservationCore
from native_observation_fanout import RequiredNativeFanout
from run_native_protection_peer import run
from run_sunspec_peer_probe import ROOT,context
from run_voter_core_parity import manifest,output
from tls_native_worker import TlsNativeWorker


def execute(args):
    work=args.work_dir.resolve()
    if work.exists() or any(work.is_relative_to(p) for p in [ROOT.parents[2],args.cpp_root,args.lsp_root,args.scala_root,args.ci_root,args.localai_root]):
        raise ValueError('New private work directory outside source repositories required')
    work.mkdir(mode=0o700)
    repos={'cpp':args.cpp_root,'lsp':args.lsp_root,'scala':args.scala_root}
    before={k:manifest(p) for k,p in repos.items()}
    commands,provenance=build(args.cpp_root,args.lsp_root,args.scala_root,args.scala_compiler,
        args.scala_library,args.scala_reflect,args.scala_dependencies,args.scala_pe_uuid,args.quicklisp,work/'build')
    transports=[]
    def factory(library,grant,directory,pki,tls,profile):
        pki.issue('native-owner','server',[],['127.0.0.1'],None)
        owner=pki.paths('native-owner');cores={'cpp':NativeObservationCore(library,grant)}
        try:
            for name in ['lsp','scala']:
                pki.issue(name,'client',[],[],None);material=pki.paths(name);env=os.environ.copy()
                env.update({'RE_TLS_CERT':str(material['cert']),'RE_TLS_KEY':str(material['key']),
                    'RE_TLS_CA':str(material['ca']),'RE_TLS_CRL':str(material['crl']),
                    'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'})
                cores[name]=TlsNativeWorker(name,grant,owner,material,context(tls,owner,True),profile,
                    directory/('native-'+name),commands[name],env)
                transports.append(cores[name].transport)
            return RequiredNativeFanout(['cpp','lsp','scala'],cores,
                scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
        except BaseException:
            for core in cores.values():core.close()
            raise
    def lose_worker(case,core):
        if case!='native-worker-loss':return None
        process=core._members['lsp']._process
        identity=process.pid
        process.kill();status=process.wait(timeout=5)
        return {'kind':'TASK_OWNED_LISP_WORKER_TERMINATION','pid':identity,'exitCode':status,
                'afterQualification':True,'beforeCommand':True}
    report=run(args.cpp_root,args.ci_root,args.localai_root,initialized=True,output=work/'run',
               shared_stream=True,core_factory=factory,extra_cases=('native-worker-loss',),before_dispatch=lose_worker)
    if before!={k:manifest(p) for k,p in repos.items()}:
        raise ValueError('Voting runtime sources changed during shared control execution')
    if any(provenance['gatePrerequisite']['voterCommits'][k]!=output(['git','-C',str(p),'rev-parse','HEAD']) for k,p in repos.items()):
        raise ValueError('Voting runtime checkout changed during execution')
    report.update({'kind':'TEST_ONLY_THREE_RUNTIME_SHARED_PLANT_CONTROL_NOT_ADMISSION',
                   'workerBuild':provenance,'workerTransports':transports,
                   'followerParity':'NOT_RUN','deployedQuorumQualified':False})
    path=work/'report.json';path.write_text(json.dumps(report,indent=2)+'\n');path.chmod(0o600)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    for name in ['cpp-root','lsp-root','scala-root','ci-root','localai-root','scala-compiler',
                 'scala-library','scala-reflect','scala-dependencies','scala-pe-uuid','quicklisp','work-dir']:
        parser.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    result=execute(parser.parse_args());print(json.dumps({'result':result['result'],'members':result['nativeMembers'],
        'deployedQuorumQualified':False,'followerParity':'NOT_RUN'}))
