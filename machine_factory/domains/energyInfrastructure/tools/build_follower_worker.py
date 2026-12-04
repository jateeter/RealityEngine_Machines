"""Offline source snapshots for a single TEST_ONLY native follower worker."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
from observation_inbox import ROOT,encode
from run_follower_classifier import snapshot,output
from run_voter_core_parity import run as run_voters,cases
from run_follower_realtime import realtime_cases

def build(args,work):
    work.mkdir(mode=0o700)
    voting=run_voters(args.cpp_root,args.lsp_root,args.scala_root,args.scala_compiler,args.scala_library,args.scala_reflect,
        args.scala_dependencies,args.quicklisp,work/'voters',profile='validity',scala_pe_uuid=args.scala_pe_uuid,
        fixture_records=cases('validity')+realtime_cases())
    if voting['result']!='PASS':raise ValueError('Voter real-time gate prerequisite failed')
    return build_binary(args,work,voting)


def build_binary(args,work,voting):
    if voting.get('result')!='PASS' or voting.get('casesCompared')!=30:raise ValueError('Fresh 30-case voter prerequisite required')
    name=args.worker;repo=getattr(args,name+'_root');source=work/name;prov=snapshot(repo,source)
    env={**os.environ,'RE_FREE_PORTS':'true','INSTANCE_CLOCK_DIR':str(work/'clocks'),'INSTANCE_KLINE_DIR':str(work/'klines'),
         'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOCACHE':str(work/'go-cache')}
    gate=ROOT/'tools/follower_gate';worker=ROOT/'tools/follower_worker'
    if name=='go':
        target=source/'cmd/energy-worker';target.mkdir()
        shutil.copy2(worker/'worker.go',target/'main.go');shutil.copy2(gate/'gate.go',target/'gate.go')
        shutil.copy2(gate/'access.go',source/'internal/pe/energy_test_access.go')
        if output([str(args.go_bin),'env','GOVERSION'])!='go'+(repo/'.go-version').read_text().strip():raise ValueError('Go version pin mismatch')
        binary=work/'go-worker';command=[args.go_bin,'build','-p=2','-trimpath','-o',binary,'./cmd/energy-worker']
        overlays=[worker/'worker.go',gate/'gate.go',gate/'access.go']
    elif name=='rust':
        target=source/'examples';target.mkdir(exist_ok=True);helper=target/'energy_gate';helper.mkdir()
        shutil.copy2(worker/'worker.rs',target/'energy-worker.rs');shutil.copy2(gate/'gate.rs',helper/'gate.rs');shutil.copy2(gate/'probe.rs',target/'energy-probe.rs')
        module=source/'src/pe/mod.rs';original=module.read_bytes();module.write_bytes(original+b'\n'+(gate/'access.rs').read_bytes())
        prov['originalPeModuleSHA256']=hashlib.sha256(original).hexdigest()
        prov['overlayPeModuleSHA256']=hashlib.sha256(module.read_bytes()).hexdigest()
        env.update({'CARGO_NET_OFFLINE':'true','CARGO_TARGET_DIR':str(work/'rust-target'),'RUSTC':str(args.cargo_bin.parent/'rustc')})
        binary=work/'rust-target/release/examples/energy-worker';command=[args.cargo_bin,'build','--jobs','2','--release','--offline','--locked','--example','energy-worker','--example','energy-probe']
        prov['buildProfile']='release'
        overlays=[worker/'worker.rs',gate/'gate.rs',gate/'access.rs',gate/'probe.rs']
    else:raise ValueError('Worker not implemented')
    with (work/'worker-build.log').open('w') as log:done=subprocess.run([str(p) for p in command],cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=600)
    (work/'worker-build-exit.json').write_text(json.dumps({'returnCode':done.returncode,'command':[str(p) for p in command]},indent=2)+'\n')
    if done.returncode:raise ValueError('Follower build failed with return code '+str(done.returncode)+'; retained log and exit receipt')
    if name=='rust':
        fixture=Path(next(p for p in voting['inputPins'] if Path(p).name=='cases.json'))
        if hashlib.sha256(fixture.read_bytes()).hexdigest()!=voting['inputPins'][str(fixture)]:raise ValueError('Fresh voter fixture bytes changed')
        probe=work/'rust-target/release/examples/energy-probe';reply=work/'release-gate-result.json'
        with (work/'release-gate-probe.log').open('w') as log:
            tested=subprocess.run([str(probe),str(ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json'),str(fixture),str(reply)],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        if tested.returncode:raise ValueError('Optimized Rust gate probe failed; retained log')
        actual=json.loads(reply.read_text());expected=cases('validity')+realtime_cases()
        if set(actual)!={'follower','cases'} or actual['follower']!='rust' or len(actual['cases'])!=30:raise ValueError('Optimized Rust gate coverage mismatch')
        for row,oracle in zip(actual['cases'],expected):
            if (set(row)!={'id','output'} or row['id']!=oracle['id'] or not isinstance(row['output'],list) or len(row['output'])!=16
                    or any(type(v) not in (int,float) or v not in (0,1) for v in row['output']) or row['output']!=oracle['expected']):raise ValueError('Optimized Rust gate differs from fresh voter oracle')
        prov['optimizedGateProbe']={'result':'PASS','casesCompared':30,'binarySHA256':hashlib.sha256(probe.read_bytes()).hexdigest(),
            'inputSHA256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'outputSHA256':hashlib.sha256(reply.read_bytes()).hexdigest()}
    prov.update({'binarySHA256':hashlib.sha256(binary.read_bytes()).hexdigest(),
                 'overlayPins':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in overlays}})
    if output(['git','-C',str(repo),'rev-parse','HEAD'])!=prov['commit'] or output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Original follower source changed')
    result={'voterPrerequisite':voting,'followerBuild':prov,'role':'NON_VOTING_SINGLE_FOLLOWER_WITH_CPP_REFERENCE'}
    (work/'worker-provenance.json').write_text(json.dumps(result,indent=2)+'\n')
    return {name:[str(binary)]},result
