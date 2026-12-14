#!/usr/bin/env python3
"""Owned live C++ witness qualification only; bounded success deliberately exits 2."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
from authenticated_observation_ingress import WriterGrant
from native_observation_core import NativeObservationCore,build_native_library
from observation_inbox import ObservationInbox,configuration
from projection_tls_fixture import fixture
from reconciliation_removal_witness import NativeRemovalWitness
from run_r06_first_window import write
from writer_authority import WriterAuthority
from durable_storage import ROOT


def refused(call,reason):
    try:call()
    except ValueError as error:
        if reason not in str(error):raise
    else:raise ValueError('Expected witness refusal missing: '+reason)
    return True


def execute(cpp_root,work_dir):
    work_dir.mkdir(mode=0o700);start=time.monotonic()
    commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    manifest=hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()
    names=['tools/reconciliation_removal_witness.py','tools/run_reconciliation_removal_witness.py','tools/test_reconciliation_removal_witness.py']
    pins={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in names};proofs=[];negative={}
    with fixture(),build_native_library(cpp_root) as (library,provenance):
        def make(name):
            directory=work_dir/name;directory.mkdir(mode=0o700)
            inbox=ObservationInbox.create(directory/'inbox',configuration('b'*64,30000,simulator_epoch='removal.'+name))
            authority=WriterAuthority.create_test_only(directory/'authority');authority.enroll_test_only(WriterGrant.scope_for(inbox))
            grant=WriterGrant.issue_test_only(inbox,authority,lease_ms=1000);core=NativeObservationCore(library,grant,operating_service=True);core.bind_owner(grant.durable_active)
            return core,grant,authority
        core,grant,authority=make('registered')
        try:
            witness=NativeRemovalWitness(core,grant);authority.revoke(grant.enrollment_id)
            before=authority.path.read_bytes()
            negative['registeredSourceRefused']=refused(lambda:witness.capture(authority.path.parent),'removal not observed')
            assert authority.path.read_bytes()==before
            removed=core.source_state(retire=True);assert removed['registered'] is False and removed['source'] is None
            before=authority.path.read_bytes();proof=witness.capture(authority.path.parent);assert authority.path.read_bytes()==before
            denial=core.attempt_simulation();assert denial['simulationInvoked'] is False and denial['simulationCallbacks']==0
            proofs.append({'case':'registered-then-explicit-removal','witness':proof,'authorityBytesUnchangedByCapture':True,'nativeAfterCapture':denial,'removalPerformedByHarness':True,'revocationPerformedByHarness':True})
            negative['reusedWitnessRefused']=refused(lambda:witness.capture(authority.path.parent),'one-use')
        finally:core.close()
        core,grant,authority=make('active')
        try:
            witness=NativeRemovalWitness(core,grant);core.source_state(retire=True);before=authority.path.read_bytes()
            negative['activeAuthorityRefused']=refused(lambda:witness.capture(authority.path.parent),'Committed original authority revocation required');assert before==authority.path.read_bytes()
            authority.revoke(grant.enrollment_id);before=authority.path.read_bytes();proof=witness.capture(authority.path.parent);assert before==authority.path.read_bytes()
            denial=core.attempt_simulation();assert denial['simulationInvoked'] is False and denial['simulationCallbacks']==0
            proofs.append({'case':'removed-then-explicit-revocation','witness':proof,'authorityBytesUnchangedByCapture':True,'nativeAfterCapture':denial,'removalPerformedByHarness':True,'revocationPerformedByHarness':True})
        finally:core.close()
        original,old_grant,old_authority=make('closed');replacement,new_grant,new_authority=make('replacement')
        try:
            witness=NativeRemovalWitness(original,old_grant)
            negative['replacementCoreRefused']=refused(lambda:NativeRemovalWitness(replacement,old_grant),'writer scope differs')
            old_authority.revoke(old_grant.enrollment_id);original.close()
            negative['closedOriginalCoreRefused']=refused(lambda:witness.capture(old_authority.path.parent),'Original live core/process required')
        finally:original.close();replacement.close()
    if manifest!=hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest() or any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha for p,sha in pins.items()):raise ValueError('Witness qualification input drift')
    result={'kind':'R06_LIVE_CPP_REVOCATION_REMOVAL_WITNESS_QUALIFICATION_NOT_ACCEPTANCE','result':'PASS_BOUNDED_WITNESS_NOT_ACCEPTANCE','executionInputCommit':commit,
      'executionAssetManifestSHA256':manifest,'qualifierSourceSHA256':pins,'cppProvenance':provenance,'pid':os.getpid(),'proofs':proofs,'negativeCases':negative,
      'elapsedSeconds':time.monotonic()-start,'nativeLibraryBuiltFresh':True,'sourceRemovalPerformedByAssessor':False,'authorityModifiedByAssessor':False,
      'externalSourcesQualified':False,'currentEngineMainQualified':False,'dispositionAuthorized':False,'serviceRetirementPerformed':False,'automaticRecoveryQualified':False,'domainAdmission':False,'fullAcceptanceCasesRun':0}
    write(work_dir/'removal-witness-result.json',result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--cpp-root',type=Path,required=True);p.add_argument('--work-dir',type=Path,required=True)
    args=p.parse_args();result=execute(args.cpp_root,args.work_dir);print(json.dumps({'result':result['result'],'proofs':len(result['proofs'])}));raise SystemExit(2)
