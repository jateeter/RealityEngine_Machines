#!/usr/bin/env python3
"""TEST_ONLY source-built C++/LSP/Scala candidate output-region parity, not deployed quorum."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from observation_inbox import ROOT, encode
from run_cpp_observation_candidate import source_inventory, output

VOTERS=('cpp','lsp','scala')


def cases(profile='classifier'):
    if profile not in {'classifier','validity','perception'}:raise ValueError('Unknown voter probe profile')
    if profile=='validity':
        from voter_gate_cases import cases as gate_cases
        return gate_cases()
    if profile=='perception':
        by_status={next(i for i,v in enumerate(c['expected']) if v):c for c in cases() if any(c['expected'])}
        specs=[('never-fed',2,[1,0,0,1]),('fresh-eligible',2,[1,1,1,0]),('fresh-held',1,[1,1,1,0]),('fresh-unknown',0,[1,1,1,0]),('paused',2,[1,0,0,1]),('removed',2,[0,0,0,1]),('ttl-expired',2,[1,0,0,1]),('refreshed',2,[1,1,1,0])]
        return [{'id':name,'input':by_status[status]['input'],'expected':bits+[0]*12} for name,status,bits in specs]
    fixtures=json.loads((ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json').read_text())['machine']['inputSequences']
    records=[{'id':f['name'],'input':f['events'][0],'seedOutput':[0]*16,'expected':json.loads(f['metadata']['expectedOutputVector'])} for f in fixtures]
    if len(records)!=97:raise ValueError('Expected all 97 authored candidate fixtures')
    by_status={next(i for i,v in enumerate(r['expected']) if v):r for r in records}
    # Explicit input/output seeds test retention without adopting it as authorization.
    for label,inp,seed,expected in [
        ('zero-clean',[0]*32,[0]*16,[0]*16),
        ('zero-prior-eligible',[0]*32,by_status[2]['expected'],by_status[2]['expected']),
        ('hold-prior-eligible',by_status[1]['input'],by_status[2]['expected'],by_status[1]['expected']),
        ('unknown-prior-held',by_status[0]['input'],by_status[1]['expected'],by_status[0]['expected']),
        ('eligible-prior-unknown',by_status[2]['input'],by_status[0]['expected'],by_status[2]['expected'])]:
        records.append({'id':label,'input':inp,'seedOutput':seed,'expected':expected})
    return records


def validate_classifier_records(records):
    if not isinstance(records,list) or not 1<=len(records)<=256:
        raise ValueError('Bounded nonempty classifier records required')
    seen=set()
    for row in records:
        if not isinstance(row,dict) or set(row)!={'id','input','seedOutput','expected'}:
            raise ValueError('Unsupported classifier fixture shape')
        if not isinstance(row['id'],str) or not 1<=len(row['id'])<=128 or row['id'] in seen:
            raise ValueError('Classifier fixture identity mismatch')
        seen.add(row['id'])
        for name,size in [('input',32),('seedOutput',16),('expected',16)]:
            values=row[name]
            if not isinstance(values,list) or len(values)!=size or any(type(v) not in (int,float) or v not in (0,1) for v in values):
                raise ValueError('Classifier fixture binary dimensions mismatch')


def validate_perception_records(records):
    if not isinstance(records,list) or not 1<=len(records)<=256:raise ValueError('Bounded perception records required')
    seen=set()
    for row in records:
        if not isinstance(row,dict) or set(row) not in ({'id','input','expected'},{'id','input','expected','bridgeClassifier'}):raise ValueError('Perception fixture shape')
        if not isinstance(row['id'],str) or not 1<=len(row['id'])<=128 or row['id'] in seen:raise ValueError('Perception fixture identity')
        seen.add(row['id'])
        if 'bridgeClassifier' in row and row['bridgeClassifier'] is not True:raise ValueError('Bridge must be explicitly true')
        for name,size in [('input',32),('expected',16)]:
            if not isinstance(row[name],list) or len(row[name])!=size or any(type(v) not in (int,float) or v not in (0,1) for v in row[name]):raise ValueError('Perception binary dimensions')


def validate_validity_records(records):
    if not isinstance(records,list) or not 1<=len(records)<=256:raise ValueError('Bounded validity records required')
    seen=set()
    for row in records:
        if not isinstance(row,dict) or set(row) not in ({'id','input','held','expected'},{'id','input','held','expected','scenario'}):raise ValueError('Validity fixture shape')
        if 'scenario' in row:
            from voter_gate_cases import cases as gate_cases
            if not isinstance(row['scenario'],str) or row['scenario'] not in {r['id'] for r in gate_cases()}:raise ValueError('Unknown validity scenario')
        if not isinstance(row['id'],str) or not 1<=len(row['id'])<=128 or row['id'] in seen:raise ValueError('Validity fixture identity')
        seen.add(row['id'])
        for name,size in [('input',32),('held',32),('expected',16)]:
            if not isinstance(row[name],list) or len(row[name])!=size or any(type(v) not in (int,float) or v not in (0,1) for v in row[name]):raise ValueError('Validity binary dimensions')


def compare(replies, fixtures):
    if not fixtures:raise ValueError('Nonempty explicit case coverage required')
    if set(replies)!=set(VOTERS):raise ValueError('All three distinct voters required; no majority or substituted voter')
    expected_ids=[f['id'] for f in fixtures]
    if len(set(expected_ids))!=len(expected_ids):raise ValueError('Duplicate case identity')
    canonical={}
    for voter in VOTERS:
        reply=replies[voter]
        if set(reply)!={'voter','cases'} or reply['voter']!=voter or [c.get('id') for c in reply['cases']]!=expected_ids:raise ValueError('Voter/case identity or coverage mismatch')
        rows=[]
        for record in reply['cases']:
            vector=record.get('output')
            if set(record)!={'id','output'} or not isinstance(vector,list) or len(vector)!=16 or any(type(v) not in (int,float) or v not in (0,1) for v in vector):raise ValueError('Non-binary or malformed voter output')
            rows.append({'id':record['id'],'output':[int(v) for v in vector]})
        canonical[voter]=encode(rows)
    agreement=len(set(canonical.values()))==1
    oracle_ok={v:all(row['output']==fixture['expected'] for row,fixture in zip(json.loads(canonical[v]),fixtures)) for v in VOTERS}
    disagreements=[fixtures[i]['id'] for i in range(len(fixtures)) if len({tuple(json.loads(canonical[v])[i]['output']) for v in VOTERS})!=1]
    return {'result':'PASS' if agreement and all(oracle_ok.values()) else 'DISAGREEMENT_OR_ORACLE_FAILURE','threeOfThreeAgreement':agreement,'expectedOutputAgreement':oracle_ok,'disagreementCases':disagreements,'canonicalOutputSHA256':{v:hashlib.sha256(canonical[v].encode()).hexdigest() for v in VOTERS},'casesCompared':len(fixtures)}


def manifest(repo):
    files=sorted(p for p in repo.rglob('*') if p.is_file() and not any(part in {'.git','target','bin','logs','run','quicklisp','node_modules','data','.regression-tests'} for part in p.relative_to(repo).parts) and (p.suffix in {'.scala','.lisp','.hpp','.cpp','.sbt','.asd','.h','.properties'} or p.name=='Makefile'))
    return hashlib.sha256(encode({str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}).encode()).hexdigest()


def run(cpp_root,lsp_root,scala_root,scala_compiler,scala_library,scala_reflect,scala_dependencies,quicklisp,work,*,profile='classifier',scala_pe_uuid=None,fixture_records=None):
    if profile not in {'classifier','validity','perception'}:raise ValueError('Unknown voter probe profile')
    if profile in {'validity','perception'} and scala_pe_uuid is None:raise ValueError('Explicit cached Scala PE UUID dependency required')
    repos={'cpp':cpp_root,'lsp':lsp_root,'scala':scala_root}
    if any(work.is_relative_to(p) for p in [ROOT.parents[2],*repos.values()]):raise ValueError('Work directory must be outside source repositories')
    work.mkdir(mode=0o700,parents=False,exist_ok=False)
    before={v:manifest(p) for v,p in repos.items()}
    commits={v:output(['git','-C',str(p),'rev-parse','HEAD']) for v,p in repos.items()}
    if any(output(['git','-C',str(p),'status','--porcelain']) for p in repos.values()):raise ValueError('Clean voter source checkouts required')
    fixture=cases(profile) if fixture_records is None else fixture_records
    validate_classifier_records(fixture) if profile=='classifier' else None
    if profile=='perception':validate_perception_records(fixture)
    if profile=='validity':validate_validity_records(fixture)
    case_file=work/'cases.json';case_file.write_text(encode({'cases':[{k:v for k,v in c.items() if k!='expected'} for c in fixture]}));case_file.chmod(0o600)
    candidate=ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json';harness=ROOT/'tools'/{'validity':'voter_gate','classifier':'voter_core','perception':'voter_perception'}[profile]
    inputs=[case_file,Path(__file__).resolve(),ROOT/'tools/run_cpp_observation_candidate.py',ROOT/'tools/observation_inbox.py',candidate,*harness.iterdir(),scala_compiler,scala_library,scala_reflect,scala_dependencies]
    if profile=='perception':inputs += [scala_pe_uuid]
    if profile=='validity':inputs += [ROOT/'tools/voter_gate_cases.py',ROOT/'tools/observation_validity_gate.hpp',scala_pe_uuid]
    input_pins={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    env=os.environ.copy();env.update({'INSTANCE_CLOCK_DIR':str(work/'clocks'),'INSTANCE_KLINE_DIR':str(work/'klines'),'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'})
    def command(name,args,cwd=None,timeout=300):
        with (work/(name+'.log')).open('w') as stream:
            done=subprocess.run([str(a) for a in args],stdout=stream,stderr=subprocess.STDOUT,cwd=cwd,env=env,timeout=timeout)
        if done.returncode:raise ValueError(name+' failed; preserved log: '+str(work/(name+'.log')))
    sources=source_inventory((cpp_root/'Makefile').read_text());binary=work/'cpp-probe'
    boost=output(['brew','--prefix','boost']);ssl=output(['brew','--prefix','openssl@3']);sdk=output(['xcrun','--show-sdk-path'])
    command('cpp-build',['c++','-std=c++20','-O0','-I'+str(cpp_root/'include'),'-I'+str(ROOT/'tools'),'-I'+boost+'/include','-I'+ssl+'/include','-isysroot',sdk,'-isystem',sdk+'/usr/include/c++/v1',*[cpp_root/p for p in sources],harness/'probe.cpp','-pthread','-L'+ssl+'/lib','-lssl','-lcrypto','-o',binary])
    command('cpp-run',[binary,candidate,case_file,work/'cpp.json'])
    classes=work/'scala-classes';classes.mkdir()
    compiler_cp=os.pathsep.join(str(p) for p in [scala_compiler,scala_library,scala_reflect])
    args_file=work/'scalac.args'
    scala_sources=sorted((scala_root/'src/main/scala').rglob('*.scala'))
    if profile in {'validity','perception'}:
        pe=scala_root/'perception-engine/src/main/scala/com/realityengine/perception'
        scala_sources += [pe/p for p in ['models/PerceptionTypes.scala','engine/PerceptionEngine.scala','engine/FoldArbitration.scala','engine/OsreFold.scala','isre/Isre.scala','api/CanonicalJson.scala']]
    scala_sources += sorted(harness.glob('*.scala'))
    args_file.write_text('\n'.join('"'+str(p)+'"' for p in scala_sources))
    dependencies=str(scala_dependencies)+(os.pathsep+str(scala_pe_uuid) if profile in {'validity','perception'} else '')
    command('scala-build',['java','-Xmx3g','-cp',compiler_cp,'scala.tools.nsc.Main','-classpath',dependencies,'-d',classes,'@'+str(args_file)],timeout=420)
    command('scala-run',['java','-Xmx2g','-cp',str(classes)+os.pathsep+dependencies,'energyprobe.Probe',candidate,case_file,work/'scala.json',classes])
    empty=work/'empty-corpus';empty.mkdir()
    asd=json.dumps(str(lsp_root/'reality-engine-lsp.asd'))
    command('lsp-run',['sbcl','--dynamic-space-size','2048','--noinform','--disable-debugger','--load',quicklisp,'--eval','(require :asdf)','--eval',f'(asdf:load-asd {asd})','--eval','(ql:quickload :reality-engine-lsp :force t :silent t)','--script',harness/'probe.lisp',candidate,case_file,work/'lsp.json',str(empty)+'/'],cwd=lsp_root)
    if before!={v:manifest(p) for v,p in repos.items()} or any(commits[v]!=output(['git','-C',str(p),'rev-parse','HEAD']) for v,p in repos.items()) or any(hashlib.sha256(p.read_bytes()).hexdigest()!=input_pins[str(p)] for p in inputs):raise ValueError('Voter or probe source changed during execution')
    replies={v:json.loads((work/(v+'.json')).read_text()) for v in VOTERS}
    result=compare(replies,fixture)
    compiled={str(p.relative_to(classes)):hashlib.sha256(p.read_bytes()).hexdigest() for p in classes.rglob('*.class')}
    result.update({'profile':profile,'authenticatedIngressQualified':False,'cppProbeBinarySHA256':hashlib.sha256(binary.read_bytes()).hexdigest(),'scalaCompiledClassesSHA256':hashlib.sha256(encode(compiled).encode()).hexdigest(),'kind':{'validity':'TEST_ONLY_VOTER_NATIVE_VALIDITY_GATE_PARITY','classifier':'TEST_ONLY_VOTER_CORE_CANDIDATE_PARITY','perception':'TEST_ONLY_VOTER_NATIVE_PERCEPTION_SLICE_PARITY'}[profile],'voterCommits':commits,'voterSourceManifestSHA256':before,'inputPins':input_pins,'projection':{'validity':'ORDERED_INGEST_AND_CALLBACK_DECISIONS_ONLY','classifier':'ORDERED_BINARY_16_CELL_OUTPUT_REGION_ONLY','perception':'SOURCE_PRESENT_ACTIVITY_COMPOSITION_AND_OPTIONAL_CLASSIFIER_BITS'}[profile],'nativeClassifierCoreParity':profile=='classifier' and result['threeOfThreeAgreement'],'nativeValidityDecisionParity':profile=='validity' and result['threeOfThreeAgreement'],'deployedQuorumQualified':False,'followerParity':'NOT_RUN','controlAction':'DENY','behavioralCasesRun':0})
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--profile',choices=['classifier','validity','perception'],default='classifier');p.add_argument('--scala-pe-uuid',type=Path)
    for name in ['cpp-root','lsp-root','scala-root','scala-compiler','scala-library','scala-reflect','scala-dependencies','quicklisp','work-dir']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();result=run(a.cpp_root.resolve(),a.lsp_root.resolve(),a.scala_root.resolve(),a.scala_compiler.resolve(),a.scala_library.resolve(),a.scala_reflect.resolve(),a.scala_dependencies.resolve(),a.quicklisp.resolve(),a.work_dir.resolve(),profile=a.profile,scala_pe_uuid=a.scala_pe_uuid.resolve() if a.scala_pe_uuid else None)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['result']=='PASS' else 1)
