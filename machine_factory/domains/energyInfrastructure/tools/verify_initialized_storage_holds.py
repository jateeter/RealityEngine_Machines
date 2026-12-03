#!/usr/bin/env python3
"""Retained synthetic initialized-storage hold/restart checks; no native control."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from durable_storage import DurableStorageStore

ROOT = Path(__file__).resolve().parents[1]

def run(output):
    output = Path(output).resolve()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError('New private output outside source package required')
    output.mkdir(mode=0o700)
    raw = (ROOT/'assets/storage-device-opening-profile.json').read_bytes()
    selector = {'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',
                'profilePath':'assets/storage-device-opening-profile.json',
                'profileSHA256':hashlib.sha256(raw).hexdigest()}
    manifest = hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()
    scenarios = []
    for name in ['PROTECTION_BLOCKED', 'RISK_UNKNOWN', 'TELEMETRY_UNKNOWN', 'STALE_STATE']:
        directory = output/name
        store = DurableStorageStore.create(directory, 'initialized.hold.'+name, selector)
        command = {'id':'before-hold', 'storagePowerKw':'-1',
                   'expectedStateSHA256':store.state_token()['expectedStateSHA256']}
        assert store.step(command)['applied']
        before = store.observe()
        if name == 'STALE_STATE':
            store.advance_evaluation_clock(2001)
        else:
            store.inject_fault(name)
        reopened = DurableStorageStore(directory, 'initialized.hold.'+name)
        held = reopened.observe()
        receipts = []
        for identity, token in [('stale-token', command['expectedStateSHA256']),
                                ('fresh-token', reopened.state_token()['expectedStateSHA256'])]:
            request = {'id':identity, 'storagePowerKw':'0', 'expectedStateSHA256':token}
            receipt = reopened.step(request)
            assert receipt['applied'] is False
            prior = reopened.export()
            assert reopened.step(request)['replayed'] is True
            assert reopened.export() == prior
            receipts.append(receipt)
        final = DurableStorageStore(directory, 'initialized.hold.'+name).observe()
        journal = reopened.export()
        # Read stored simulator receipts independently of nullable telemetry.
        applied = [e['receipt'] for e in journal['events'] if e['operation']=='STEP' and e['receipt']['applied']]
        checks = {
            'onlyInitialChargeApplied':len(applied)==1,
            'openingPreserved':final['openingInitialization']==before['openingInitialization'],
            'wireCountersUnchanged':final['blockHex']==held['blockHex'],
            'stateUnchangedByRefusedCommands':final==held,
            'bothCommandsRefused':all(not r['applied'] for r in receipts),
            'staleTokenRefused':receipts[0]['stateBinding']['matched'] is False,
            'freshTokenCannotBypassHold':receipts[1]['stateBinding']['matched'] is True,
            'noAuthority':final['controlAction']=='DENY' and final['simulationOnly'] is True,
        }
        scenarios.append({'name':name,'checks':checks,'receipts':receipts,
                          'journalSHA256':hashlib.sha256(json.dumps(journal,sort_keys=True).encode()).hexdigest()})
    report = {'kind':'INITIALIZED_STORAGE_DURABLE_HOLDS_NOT_ACCEPTANCE',
              'result':'PASS' if all(all(s['checks'].values()) for s in scenarios) else 'FAIL',
              'scenarios':scenarios,'sourceManifestSHA256':manifest,
              'sourcesUnchanged':manifest==hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
              'machinesCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
              'openingTransportAuthenticated':False,'nativeControlExercised':False,
              'fullAcceptanceCasesRun':0,'domainAdmission':False,'controlAction':'DENY'}
    if not report['sourcesUnchanged']: report['result']='FAIL'
    path=output/'report.json';path.write_text(json.dumps(report,indent=2)+'\n');path.chmod(0o600)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    result=run(parser.parse_args().output)
    print(json.dumps({'result':result['result'],'scenarios':len(result['scenarios'])}))
    raise SystemExit(result['result']!='PASS')
