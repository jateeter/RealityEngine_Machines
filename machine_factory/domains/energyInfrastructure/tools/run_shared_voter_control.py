#!/usr/bin/env python3
"""Isolated three-runtime shared plant control/accounting; followers not run."""
import argparse
import json
import os
import time
from pathlib import Path
from build_voter_workers import build
from native_observation_core import NativeObservationCore
from native_observation_fanout import RequiredNativeFanout
from run_native_protection_peer import run
from run_sunspec_peer_probe import ROOT,context
from run_voter_core_parity import manifest,output
from tls_native_worker import TlsNativeWorker
from shared_control_failures import AUTHORITY_CASES,inject_authority_failure,validate_authority_trace


class TracedNativeMember:
    """Record real member calls; never replay answers or alter decisions."""
    def __init__(self,name,member,trace,scope_sequence=None):
        self.name,self.member,self.trace,self.scope_sequence=name,member,trace,scope_sequence
        self._delivery_bounds=None
    def __getattr__(self,key):return getattr(self.member,key)
    def _call(self,method,*args):
        started=time.monotonic_ns()
        event={'sequence':len(self.trace)+1,'member':self.name,'method':method,'startedMonotonicNs':started}
        if method=='attempt_simulation' and self._delivery_bounds is not None:
            first,last=self._delivery_bounds
            event['qualificationAgeLowerMs']=(started-last)/1000000
            event['qualificationAgeUpperMs']=(started-first)/1000000
        if self.scope_sequence is not None:event['nativeScopeSequence']=self.scope_sequence
        try:result=getattr(self.member,method)(*args)
        except (OSError,ValueError) as error:
            self.trace.append({**event,'errorType':type(error).__name__,'durationMs':(time.monotonic_ns()-started)/1000000});raise
        finished=time.monotonic_ns()
        if method=='deliver' and result.get('ingested'):self._delivery_bounds=(started,finished)
        self.trace.append({**event,'result':json.loads(json.dumps(result)),'finishedMonotonicNs':finished,'durationMs':(finished-started)/1000000})
        return result
    def deliver(self,*args):return self._call('deliver',*args)
    def attempt_simulation(self):return self._call('attempt_simulation')


def execute(args):
    work=args.work_dir.resolve()
    if work.exists() or any(work.is_relative_to(p) for p in [ROOT.parents[2],args.cpp_root,args.lsp_root,args.scala_root,args.ci_root,args.localai_root]):
        raise ValueError('New private work directory outside source repositories required')
    work.mkdir(mode=0o700)
    repos={'cpp':args.cpp_root,'lsp':args.lsp_root,'scala':args.scala_root}
    before={k:manifest(p) for k,p in repos.items()}
    commands,provenance=build(args.cpp_root,args.lsp_root,args.scala_root,args.scala_compiler,
        args.scala_library,args.scala_reflect,args.scala_dependencies,args.scala_pe_uuid,args.quicklisp,work/'build')
    transports=[];decisions=[];factory_number=0;current_grant=None
    def factory(library,grant,directory,pki,tls,profile):
        nonlocal factory_number,current_grant
        factory_number+=1;current_grant=grant
        if factory_number==1:
            pki.issue('native-owner','server',[],['127.0.0.1'],None)
            for name in ['lsp','scala']:pki.issue(name,'client',[],[],None)
        owner=pki.paths('native-owner');cores={'cpp':TracedNativeMember('cpp',NativeObservationCore(library,grant),decisions,factory_number)}
        try:
            for name in ['lsp','scala']:
                material=pki.paths(name);env=os.environ.copy()
                env.update({'RE_TLS_CERT':str(material['cert']),'RE_TLS_KEY':str(material['key']),
                    'RE_TLS_CA':str(material['ca']),'RE_TLS_CRL':str(material['crl']),
                    'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'})
                actual=TlsNativeWorker(name,grant,owner,material,context(tls,owner,True),profile,
                    directory/('native-'+name+'-'+str(factory_number)),commands[name],env)
                cores[name]=TracedNativeMember(name,actual,decisions,factory_number)
                transports.append(cores[name].transport)
            return RequiredNativeFanout(['cpp','lsp','scala'],cores,
                scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM')
        except BaseException:
            for core in cores.values():core.close()
            raise
    def lose_worker(case,core):
        if case in AUTHORITY_CASES:return inject_authority_failure(case,core,current_grant)
        if case!='native-worker-loss':return None
        process=core._members['lsp']._process
        if process.poll() is not None:raise ValueError('Worker unavailable before planned loss')
        identity=process.pid
        process.kill();status=process.wait(timeout=5)
        return {'kind':'TASK_OWNED_LISP_WORKER_TERMINATION','pid':identity,'exitCode':status,
                'afterQualification':True,'beforeCommand':True}
    try:
        report=run(args.cpp_root,args.ci_root,args.localai_root,initialized=True,output=work/'run',
                   shared_stream=True,core_factory=factory,extra_cases=('native-worker-loss',)+(AUTHORITY_CASES if getattr(args,'authority_negatives',False) else ()),
                   before_dispatch=lose_worker,warmup_qualification=True)
    finally:
        trace_path=work/'native-decision-trace.json'
        trace_path.write_text(json.dumps(decisions,indent=2)+'\n');trace_path.chmod(0o600)
    if before!={k:manifest(p) for k,p in repos.items()}:
        raise ValueError('Voting runtime sources changed during shared control execution')
    if any(provenance['gatePrerequisite']['voterCommits'][k]!=output(['git','-C',str(p),'rev-parse','HEAD']) for k,p in repos.items()):
        raise ValueError('Voting runtime checkout changed during execution')
    authority_trace=validate_authority_trace(report,decisions) if getattr(args,'authority_negatives',False) else None
    report.update({'authorityFaultTraceValidation':authority_trace,'kind':'TEST_ONLY_THREE_RUNTIME_SHARED_PLANT_CONTROL_NOT_ADMISSION',
                   'workerBuild':provenance,'workerTransports':transports,'nativeDecisionTrace':decisions,
                   'freshNativeScopesPerScenario':factory_number,
                   'authorityBoundaryNegatives':bool(getattr(args,'authority_negatives',False)),
                   'followerParity':'NOT_RUN','deployedQuorumQualified':False})
    path=work/'report.json';path.write_text(json.dumps(report,indent=2)+'\n');path.chmod(0o600)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    parser.add_argument('--authority-negatives',action='store_true',help='Add actual native lease expiry and durable revocation at command use')
    for name in ['cpp-root','lsp-root','scala-root','ci-root','localai-root','scala-compiler',
                 'scala-library','scala-reflect','scala-dependencies','scala-pe-uuid','quicklisp','work-dir']:
        parser.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    result=execute(parser.parse_args());print(json.dumps({'result':result['result'],'members':result['nativeMembers'],
        'deployedQuorumQualified':False,'followerParity':'NOT_RUN'}))
