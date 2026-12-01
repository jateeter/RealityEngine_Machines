#!/usr/bin/env python3
"""Fresh-build isolated C++ core probe; no shared objects/binaries/services are modified."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]

def output(args):return subprocess.run(args,capture_output=True,text=True,check=True,timeout=30).stdout.strip()
def source_inventory(makefile):
    line=re.search(r'^SRC := (.+)$',makefile,re.M)
    if not line:raise ValueError('Native source inventory not found')
    sources=line[1].split()
    if not sources or any(not re.fullmatch(r'src/[a-z_]+\.cpp',p) for p in sources):raise ValueError('Unsupported native source inventory')
    return sources

def validate_report(report):
    required={'result':'PASS','nativeFixturesPassed':97,'requiredDimension':98032,'inputOffset':97984,'outputOffset':98016,'nativeCoreExecuted':True,'httpServerStarted':False,'peServiceSourceRegistrationPerformed':False,'acceptedDomainSourceActivationPerformed':False,'nativePeCoreSourceRegistrationPerformed':True,'nativePeCoreSensorIngressPerformed':True,'nativePeSensorTTLms':250,'expiredSensorReportedInactive':True,'expiredInputZeroed':True,'expiredOutputRetainedEligible':True,'expiredEmittedNewOutput':False,'deactivatedInputRetainedEligible':True,'deactivatedEmittedNewOutput':True,'removedInputRetainedEligible':True,'removedEmittedNewOutput':True,'freshIngressRecoveredDataClassification':True,'operationalLeaseEnforcementImplemented':False,'nativeSimulationValidityGateImplemented':True,'nativeSimulationGateScenariosPassed':25,'simulationCallbacksInvoked':2,'simulationCallbacksOnDenial':0,'operatingCommandGatewayImplemented':False,'activationAllowed':False,'controlAction':'DENY','behavioralCasesRun':0,'unmatchedEmittedNewOutput':False,'explicitHoldReplacedEligible':True,'explicitUnknownReplacedHold':True,'eligibleClassificationRestored':True,'repeatedEligibleEmittedNewOutput':True}
    if any(type(report.get(k)) is not type(v) or report[k]!=v for k,v in required.items()):raise ValueError('Native rehearsal scope/result mismatch')
    if report.get('zeroSeedOnUnmatched')!=[0]*16 or type(report.get('priorEligibleOutputRetained')) is not bool:raise ValueError('Invalid native unmatched-input observation')
    if report.get('priorOutputSeedOnUnmatched')!=([0,0,1]+[0]*13 if report['priorEligibleOutputRetained'] else [0]*16):raise ValueError('Native retention finding contradicts observed output')

def run(cpp_root):
    from verify_observation_candidate import verify
    contract=verify(ROOT)
    makefile=(cpp_root/'Makefile').read_text();sources=source_inventory(makefile)
    def manifest():
        files=[cpp_root/'Makefile',*(cpp_root/p for p in sources),*sorted((cpp_root/'include').rglob('*.hpp'))]
        return {str(p.relative_to(cpp_root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    before=manifest();commit=output(['git','-C',str(cpp_root),'rev-parse','HEAD'])
    candidate=ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json';harness=ROOT/'tools/probe_observation_candidate_cpp.cpp'
    candidate_sha=hashlib.sha256(candidate.read_bytes()).hexdigest();harness_sha=hashlib.sha256(harness.read_bytes()).hexdigest()
    gate=ROOT/'tools/observation_validity_gate.hpp';gate_sha=hashlib.sha256(gate.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='energy-native-candidate-') as td:
        work=Path(td);binary=work/'candidate-probe';boost=output(['brew','--prefix','boost']);openssl=output(['brew','--prefix','openssl@3']);sdk=output(['xcrun','--show-sdk-path'])
        command=['c++','-std=c++20','-O0','-I'+str(cpp_root/'include'),'-I'+boost+'/include','-I'+openssl+'/include','-isysroot',sdk,'-isystem',sdk+'/usr/include/c++/v1',*(str(cpp_root/p) for p in sources),str(harness),'-pthread','-L'+openssl+'/lib','-lssl','-lcrypto','-o',str(binary)]
        built=subprocess.run(command,capture_output=True,text=True,timeout=300)
        if built.returncode:raise ValueError('Fresh native build failed: '+built.stderr[-5000:])
        after=manifest()
        if before!=after or commit!=output(['git','-C',str(cpp_root),'rev-parse','HEAD']):raise ValueError('Native source changed during compilation')
        env=os.environ.copy();env['INSTANCE_CLOCK_DIR']=str(work/'clocks')
        child=subprocess.run([str(binary),str(candidate)],capture_output=True,text=True,check=True,timeout=60,env=env)
        report=json.loads(child.stdout);validate_report(report)
        if candidate_sha!=hashlib.sha256(candidate.read_bytes()).hexdigest() or harness_sha!=hashlib.sha256(harness.read_bytes()).hexdigest() or gate_sha!=hashlib.sha256(gate.read_bytes()).hexdigest():raise ValueError('Candidate/harness changed during rehearsal')
        report['activationBlockers']=['No independently enforced execution-validity lease is implemented','Expired sensor input is zero but previous eligible output persists','Deactivated or removed sensor input persists through native PE feedback and emits a new eligible classification']
        if report['priorEligibleOutputRetained']:report['activationBlockers'].append('Unmatched input with prior output seed retains ELIGIBLE classification')
        return {**report,'kind':'TEST_ONLY_CPP_RE_PE_CORE_CANDIDATE_REHEARSAL','cppCommit':output(['git','-C',str(cpp_root),'rev-parse','HEAD']),
            'cppWorktreeDirty':bool(output(['git','-C',str(cpp_root),'status','--porcelain'])),'cppSourceManifestSHA256':hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),
            'candidateSHA256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'harnessSHA256':hashlib.sha256(harness.read_bytes()).hexdigest(),'validityGateSHA256':gate_sha,'probeBinarySHA256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'compiler':output(['c++','--version']).splitlines()[0],'contractBinaryInputsChecked':contract['binaryInputsChecked'],'nativeQuorumVerified':False,'simulationOnly':True,'domainAdmissionPerformed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--cpp-root',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.cpp_root.resolve()),indent=2))
