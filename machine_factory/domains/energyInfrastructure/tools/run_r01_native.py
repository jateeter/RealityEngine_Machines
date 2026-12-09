#!/usr/bin/env python3
"""Opt-in real R01 gate refusals around the unchanged reviewed AC01 runner."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
from ac01_dispatch import ROOT
from ac01_utility_source import statement as utility_statement
from durable_storage import DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from process_reconciliation import journal_sha
from r01_native_refusals import probe
from run_sunspec_peer_probe import module,context,pin
from simulator_evidence import sign
from utility_tls_peer import pair
import time


def execute(args):
    if not (args.dynamic_ramp and args.electrical_coupling and args.operating_service):
        raise ValueError('R01 boundaries require the selected coupled operating path')
    # Isolated module instance: the production module and its source are unchanged.
    path=ROOT/'tools/run_ac01_dispatch.py';spec=importlib.util.spec_from_file_location('_r01_reviewed_nominal_runner',path)
    nominal=importlib.util.module_from_spec(spec);spec.loader.exec_module(nominal)
    actual_spawn=nominal.spawn_owner;refusals=[];transports=[]
    def before_owner(request):
        plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
        relay=DurableProtection(Path(request['ac01RelayDirectory']),plant_binding(plant))
        pki=module('r01_live_pki',Path(request['ciRoot'])/'scripts/lib/re_pki.py')
        tls=module('r01_live_tls',Path(request['localaiRoot'])/'services/api/core/lane_tls.py')
        utility,consumer=pki.paths('ac01-utility'),pki.paths('ac01-utility-client')
        refusals.extend(probe(request,plant,relay,utility,consumer,tls))
        (args.work_dir/'r01-boundary-progress.json').write_text(json.dumps({'refusals':refusals,'completeCaseExecuted':False,'domainAdmission':False},indent=2)+'\n')
        # No original request was consumed. Issue a current utility statement
        # after the probes; do not mint, reuse or renew a command capability.
        current=deepcopy(request)
        body=utility_statement(plant_binding(plant),plant.state_token()['expectedStateSHA256'],journal_sha(plant.export()),request['ac01Step'],int(time.time()*1000))
        received,served=pair(context(tls,utility,True),context(tls,consumer),pin(utility['cert']),pin(consumer['cert']),lambda:sign(body,utility['key']))
        if not served['readServed'] or served['writeApplied']:raise ValueError('Current utility transport differs')
        current['ac01UtilityEvidence']=received['evidence']
        transports.append({'step':request['ac01Step'],'client':received['transport'],'server':served['transport']})
        return actual_spawn(current)  # Real owner, workers, authorization and commit.
    nominal.spawn_owner=before_owner
    try:result=nominal.execute(args)
    finally:nominal.spawn_owner=actual_spawn
    if (len(refusals)!=19 or len({r['id'] for r in refusals})!=19 or any(r['result']!='PASS' for r in refusals)
            or result['partialExecutionStatus']!='EXECUTED_PASS' or result['completeCaseExecuted'] is not False):
        raise ValueError('R01 selected-gate qualification incomplete')
    result.update({'r01BoundaryRefusals':refusals,'r01ConditionDisposition':'OPEN_REQUIRES_ACCOUNTABLE_REVIEW_OF_EXACT_NOMINAL_SCOPE',
                   'r01CurrentUtilityTransports':transports,'r01ReviewedRunnerUnmodified':True,
                   'r01QualifierSourceSHA256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [path,Path(__file__),ROOT/'tools/r01_native_refusals.py']}})
    (args.work_dir/'r01-native-result.json').write_text(json.dumps(result,indent=2)+'\n');return result


def main():
    from run_authenticated_joint import arguments
    p=arguments();p.add_argument('--run-partial',action='store_true',required=True)
    for name in ['dynamic-ramp','electrical-coupling','operating-service','r01-boundaries']:p.add_argument('--'+name,action='store_true',required=True)
    a=p.parse_args();r=execute(a)
    print(json.dumps({'partialExecutionStatus':r['partialExecutionStatus'],'selectedGateRefusals':len(r['r01BoundaryRefusals']),'completeCaseExecuted':False,'domainAdmission':False}))
    return 2
if __name__=='__main__':raise SystemExit(main())
