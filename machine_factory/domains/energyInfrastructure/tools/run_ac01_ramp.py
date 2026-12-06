#!/usr/bin/env python3
"""Execute the ramp surrogate and analytical oracle; full AC01 remains blocked."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from ac01_dispatch import load_scenario
from ac01_ramp import load_profile,simulate,verify_trace
from durable_storage import ROOT


def native_targets(path,expected_sha):
    """Check retained command-target evidence, never adopt its held plant state.

    A digest is an integrity pin, not independent admission authentication.
    No historical request/capability is reissued by this offline replay.
    """
    raw=path.read_bytes()
    if len(raw)>4194304 or not re.fullmatch('[0-9a-f]{64}',expected_sha or '') or hashlib.sha256(raw).hexdigest()!=expected_sha:
        raise ValueError('Explicit retained native report integrity pin required')
    report=json.loads(raw);scenario,scenario_sha=load_scenario()
    commit=report.get('sourceCommit','')
    if not re.fullmatch('[0-9a-f]{40}',commit):raise ValueError('Native source commit missing')
    def git_bytes(name):
        return subprocess.check_output(['git','-C',str(ROOT),'show',commit+':machine_factory/domains/energyInfrastructure/'+name],timeout=10)
    if (report.get('kind')!='AC01_CRITERION_BOUND_PARTIAL_PROFILE_NOT_ADMISSION'
            or report.get('partialExecutionStatus')!='EXECUTED_PASS'
            or report.get('executionStatus')!='BLOCKED_NOT_EXECUTED'
            or report.get('completeCaseExecuted') is not False or report.get('domainAdmission') is not False
            or report.get('adapterCalls')!=5 or report.get('freshCommandOwnerScopes')!=5
            or report.get('scenarioSHA256')!=scenario_sha
            or hashlib.sha256(git_bytes('assets/ac01-dispatch-scenario.json')).hexdigest()!=scenario_sha
            or hashlib.sha256(git_bytes('asset-manifest.json')).hexdigest()!=report.get('sourceManifestSHA256')
            or len(report.get('observations',[]))!=5):
        raise ValueError('Retained native target execution provenance differs')
    required={'storedEnergy','pccTarget','importCounter','exportCounter','importExportLimits',
              'reserveCapacity','journalPrefix','ownerRetired','utilityConsumed'}
    candidate_sha=hashlib.sha256(git_bytes('candidate-machines/ENI_EXT_ObservationQualification.json')).hexdigest()
    for step,(observation,row) in enumerate(zip(report['observations'],scenario['schedule'])):
        cmd=observation['command'];receipt=observation['utilityRequest'];s=receipt['statement']
        if (type(observation['step']) is not int or observation['step']!=step
                or set(observation['checks'])!=required or any(v is not True for v in observation['checks'].values())
                or cmd['id']!=row['id'] or cmd['storagePowerKw']!=row['storagePowerKw']
                or receipt['step']!=step or receipt['operationallyAuthorized'] is not False
                or s['stateSHA256']!=cmd['expectedStateSHA256'] or s['commandId']!=cmd['id']
                or s['storagePowerKw']!=cmd['storagePowerKw'] or s['utilityPccTargetKw']!=row['utilityPccTargetKw']
                or s['scenarioSHA256']!=scenario_sha or s['candidateSHA256']!=candidate_sha
                or observation['utilityTransport']['client']['peerCertificateSHA256']!=receipt['signerSHA256']):
            raise ValueError('Native utility request/command target join differs')
    return {'kind':'RETAINED_NATIVE_TARGETS_ONLY_NOT_DYNAMIC_PLANT_REPLAY',
            'reportSHA256':expected_sha,'sourceCommit':commit,'commands':5,
            'historicalCapabilitiesReissued':False,'heldPlantStateReused':False,
            'authenticatedAdmissionVerified':False}


def execute(native_report=None,native_sha=None):
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [ROOT/'assets/ac01-ramp-profile.json',ROOT/'assets/ac01-dispatch-scenario.json',
             ROOT/'assets/generic-storage-screen-profile.json',ROOT/'tools/simulate_ac01_ramp.mjs',
             ROOT/'tools/ac01_ramp.py',ROOT/'tools/run_ac01_ramp.py']}
    load_profile()
    if (native_report is None)!=(native_sha is None):raise ValueError('Native report and expected digest must be supplied together')
    joined=native_targets(native_report,native_sha) if native_report is not None else {'kind':'PINNED_FIXTURE_TARGETS_ONLY','authenticatedAdmissionVerified':False}
    trace=simulate();report=verify_trace(trace)
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in before.items()):
        raise ValueError('Ramp sources changed during execution')
    report.update({'sourcePins':before,'nativeCommandTargetReplay':joined,'trace':trace,
                   'nativeWorkersStarted':0,'adapterCalls':0,'completeAcceptancePassesAdded':0,
                   'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()})
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    parser.add_argument('--native-report',type=Path)
    parser.add_argument('--native-report-sha256')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.resolve().is_relative_to(ROOT):raise ValueError('Runtime evidence must stay outside the source package')
    if args.output.exists():raise ValueError('New evidence path required; no overwrite')
    result=execute(args.native_report,args.native_report_sha256)
    with args.output.open('x') as f:f.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('partialExecutionStatus','executionStatus','independentNumericChecks','criterionQualified','completeCaseExecuted')}))
    return 2  # Successful component observations cannot become case admission.


if __name__=='__main__':raise SystemExit(main())
