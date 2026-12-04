#!/usr/bin/env python3
"""Isolated native classifier followers; never voter membership or control qualification."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
from run_voter_core_parity import run as run_voters,cases,manifest,output
from observation_inbox import ROOT,encode
from prepared_storage_adapter import source_snapshot


def compare_followers(voter_replies,followers,fixtures):
    from run_voter_core_parity import compare
    voters=compare(voter_replies,fixtures)
    if voters['result']!='PASS':
        return {'result':'VOTER_DISAGREEMENT','voters':voters,'followers':{k:'not-compared' for k in ['rust','go']}}
    if not isinstance(followers,dict) or set(followers)!={'rust','go'}:raise ValueError('Both distinct conformance followers required')
    agreed=voter_replies['cpp']['cases'];verdicts={}
    for name,reply in followers.items():
        if not isinstance(reply,dict) or set(reply)!={'follower','cases'} or reply['follower']!=name:
            raise ValueError('Follower identity/shape mismatch')
        rows=reply['cases']
        if not isinstance(rows,list) or len(rows)!=len(fixtures):raise ValueError('Follower coverage mismatch')
        different=[]
        for actual,expected in zip(rows,agreed):
            if set(actual)!={'id','output'} or actual['id']!=expected['id'] or not isinstance(actual['output'],list) or len(actual['output'])!=16 or any(type(v) not in (int,float) or v not in (0,1) for v in actual['output']):
                raise ValueError('Follower row identity/output mismatch')
            if actual['output']!=expected['output']:different.append(actual['id'])
        verdicts[name]={'verdict':'agrees' if not different else 'differs','differentCases':different}
    return {'result':'PASS' if all(v['verdict']=='agrees' for v in verdicts.values()) else 'FOLLOWER_DISAGREEMENT',
            'voters':voters,'followers':verdicts,'followersVote':False}


def snapshot(repo,destination):
    if output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Clean follower source checkout required')
    commit=output(['git','-C',str(repo),'rev-parse','HEAD'])
    raw=subprocess.run(['git','-C',str(repo),'archive',commit],capture_output=True,check=True).stdout
    destination.mkdir(mode=0o700)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(destination,filter='data')
    return {'commit':commit,'archiveSHA256':hashlib.sha256(raw).hexdigest()}


def run(args,fixtures=None,*,profile='classifier'):
    args.profile=profile
    work=args.work_dir
    roots=[ROOT.parents[2],args.cpp_root,args.lsp_root,args.scala_root,args.rust_root,args.go_root]
    if work.exists() or any(work.is_relative_to(p) for p in roots):raise ValueError('New private work outside source required')
    work.mkdir(mode=0o700)
    args.fixture_records=cases(profile) if fixtures is None else fixtures
    args.source_pins=source_snapshot()
    voting=run_voters(args.cpp_root,args.lsp_root,args.scala_root,args.scala_compiler,args.scala_library,
        args.scala_reflect,args.scala_dependencies,args.quicklisp,work/'voters',fixture_records=args.fixture_records,profile=profile,scala_pe_uuid=getattr(args,'scala_pe_uuid',None))
    if voting['result']!='PASS':raise ValueError('Three voters did not agree')
    return run_followers(args,work,voting)


def run_followers(args,work,voting):
    provenance={};env={**os.environ,'RE_FREE_PORTS':'true','INSTANCE_CLOCK_DIR':str(work/'clocks'),'INSTANCE_KLINE_DIR':str(work/'klines'),
        'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOCACHE':str(work/'go-cache'),'CARGO_TARGET_DIR':str(work/'rust-target'),'CARGO_NET_OFFLINE':'true','RUSTC':str(args.cargo_bin.parent/'rustc')}
    for name,repo in [('rust',args.rust_root),('go',args.go_root)]:provenance[name]=snapshot(repo,work/name)
    harness=ROOT/'tools'/{'classifier':'follower_core','perception':'follower_perception','validity':'follower_gate'}[args.profile]
    rust=work/'rust/examples/energy-probe.rs';rust.parent.mkdir(exist_ok=True);shutil.copy2(harness/'probe.rs',rust)
    go=work/'go/cmd/energy-probe/main.go';go.parent.mkdir();shutil.copy2(harness/'probe.go',go)
    if args.profile=='validity':
        helper=work/'rust/examples/energy_gate';helper.mkdir()
        shutil.copy2(harness/'gate.rs',helper/'gate.rs')
        shutil.copy2(harness/'gate.go',go.parent/'gate.go')
        access_rust=harness/'access.rs';access_go=harness/'access.go'
        mod=work/'rust/src/pe/mod.rs'
        original=mod.read_bytes();mod.write_bytes(original+b'\n'+access_rust.read_bytes())
        shutil.copy2(access_go,work/'go/internal/pe/energy_test_access.go')
        provenance['rust']['testAccessOverlay']={'originalModuleSHA256':hashlib.sha256(original).hexdigest(),
            'accessSHA256':hashlib.sha256(access_rust.read_bytes()).hexdigest(),'moduleWithAccessSHA256':hashlib.sha256(mod.read_bytes()).hexdigest()}
        provenance['go']['testAccessOverlay']={'accessSHA256':hashlib.sha256(access_go.read_bytes()).hexdigest()}
    def command(label,argv,cwd):
        with (work/(label+'.log')).open('w') as stream:
            p=subprocess.run([str(a) for a in argv],cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=600)
        if p.returncode:raise ValueError(label+' failed; retained log')
    command('rust-build',[args.cargo_bin,'build','--offline','--locked','--example','energy-probe'],work/'rust')
    version=output([str(args.go_bin),'env','GOVERSION']);pin=(args.go_root/'.go-version').read_text().strip()
    if version!='go'+pin:raise ValueError('Go toolchain differs from the repository pin')
    command('go-build',[args.go_bin,'build','-trimpath','-o',work/'go-probe','./cmd/energy-probe'],work/'go')
    fixture=work/'voters/cases.json';candidate=ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json'
    for name,binary in [('rust',work/'rust-target/debug/examples/energy-probe'),('go',work/'go-probe')]:
        command(name+'-run',[binary,candidate,fixture,work/(name+'.json')],work)
        provenance[name]['binarySHA256']=hashlib.sha256(binary.read_bytes()).hexdigest()
    replies={v:json.loads((work/'voters'/(v+'.json')).read_text()) for v in ['cpp','lsp','scala']}
    followers={v:json.loads((work/(v+'.json')).read_text()) for v in ['rust','go']}
    result=compare_followers(replies,followers,args.fixture_records)
    for name,repo in [('rust',args.rust_root),('go',args.go_root)]:
        if output(['git','-C',str(repo),'rev-parse','HEAD'])!=provenance[name]['commit'] or output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Follower source changed during verification')
    if source_snapshot()!=args.source_pins:raise ValueError('Energy source package changed during follower comparison')
    result.update({'kind':{'classifier':'TEST_ONLY_ENERGY_CLASSIFIER_FOLLOWER_COMPARISON','perception':'TEST_ONLY_ENERGY_PERCEPTION_SLICE_FOLLOWER_COMPARISON','validity':'TEST_ONLY_ENERGY_VALIDITY_GATE_FOLLOWER_COMPARISON'}[args.profile],'votingBuild':voting,'followerBuild':provenance,
        'machinesCommit':output(['git','-C',str(ROOT),'rev-parse','HEAD']),
        'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
        'casesCompared':len(args.fixture_records),'nativeControlFollowerParity':'BOUNDED_LOCAL_VALIDITY_GATE' if args.profile=='validity' else 'NOT_RUN','authenticatedFollowerIngress':'NOT_RUN','peFollowerParity':'BOUNDED_SOURCE_LIFECYCLE_SLICE' if args.profile=='perception' else 'NOT_RUN',
        'domainAdmission':False,'controlAction':'DENY'})
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

def parser():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True)
    p.add_argument('--scala-pe-uuid',type=lambda s:Path(s).resolve())
    for name in ['cpp-root','lsp-root','scala-root','rust-root','go-root','scala-compiler','scala-library','scala-reflect','scala-dependencies','quicklisp','go-bin','cargo-bin','work-dir']:
        p.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    return p

if __name__=='__main__':
    a=parser().parse_args();r=run(a);print(json.dumps({'result':r['result'],'followers':r['followers'],'casesCompared':r['casesCompared']}));raise SystemExit(r['result']!='PASS')
