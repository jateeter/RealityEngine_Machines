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
    name=args.worker;repo=getattr(args,name+'_root');source=work/name;prov=snapshot(repo,source)
    env={**os.environ,'RE_FREE_PORTS':'true','INSTANCE_CLOCK_DIR':str(work/'clocks'),'INSTANCE_KLINE_DIR':str(work/'klines'),
         'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOCACHE':str(work/'go-cache')}
    gate=ROOT/'tools/follower_gate';worker=ROOT/'tools/follower_worker'
    if name!='go':raise ValueError('Worker not implemented')
    target=source/'cmd/energy-worker';target.mkdir()
    shutil.copy2(worker/'worker.go',target/'main.go');shutil.copy2(gate/'gate.go',target/'gate.go')
    shutil.copy2(gate/'access.go',source/'internal/pe/energy_test_access.go')
    if output([str(args.go_bin),'env','GOVERSION'])!='go'+(repo/'.go-version').read_text().strip():raise ValueError('Go version pin mismatch')
    binary=work/'go-worker';command=[args.go_bin,'build','-trimpath','-o',binary,'./cmd/energy-worker']
    with (work/'worker-build.log').open('w') as log:done=subprocess.run([str(p) for p in command],cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=600)
    if done.returncode:raise ValueError('Follower build failed; retained log')
    prov.update({'binarySHA256':hashlib.sha256(binary.read_bytes()).hexdigest(),
                 'overlayPins':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [worker/'worker.go',gate/'gate.go',gate/'access.go']}})
    if output(['git','-C',str(repo),'rev-parse','HEAD'])!=prov['commit'] or output(['git','-C',str(repo),'status','--porcelain']):raise ValueError('Original follower source changed')
    result={'voterPrerequisite':voting,'followerBuild':prov,'role':'NON_VOTING_SINGLE_FOLLOWER_WITH_CPP_REFERENCE'}
    (work/'worker-provenance.json').write_text(json.dumps(result,indent=2)+'\n')
    return {name:[str(binary)]},result
