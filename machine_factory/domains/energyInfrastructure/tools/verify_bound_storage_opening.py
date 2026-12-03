#!/usr/bin/env python3
"""Execute SQLite-backed bound initialization and an independent Fraction oracle."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from durable_storage import DurableStorageStore
ROOT=Path(__file__).resolve().parents[1]
FILES=['tools/verify_bound_storage_opening.py','tools/run_bound_storage_opening.mjs','tools/evaluate_initialized_journal_storage.mjs','tools/resolve_storage_opening.mjs','tools/simulate_storage_component.mjs','tools/storage_execution_journal.mjs','tools/durable_storage.py','assets/storage-device-opening-profile.json','assets/storage-device-opening-history.json','assets/storage-device-opening-source-ledger.json','assets/storage-device-opening-meter-interval.json']
def pins():return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES}

def run(output, projection_factory=None, initialization_factory=None):
    output=Path(output).resolve()
    if output.exists() or output.is_relative_to(ROOT):raise ValueError('New private output outside source package required')
    output.mkdir(mode=0o700)
    before=pins();raw=(ROOT/'assets/storage-device-opening-profile.json').read_bytes()
    selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(raw).hexdigest()}
    if initialization_factory is not None:
        if not callable(initialization_factory):raise ValueError('Explicit trusted initialization callback required')
        selector=initialization_factory(deepcopy(selector),output)
    store=DurableStorageStore.create(output/'plant','bound.sqlite.oracle.v1',selector)
    opening=store.observe();receipts=[];commands=[]
    for identity,power in [('ramp-charge','-1'),('discharge','1'),('idle','0'),('charge','-2')]:
        command={'id':identity,'storagePowerKw':power,'expectedStateSHA256':store.state_token()['expectedStateSHA256']}
        commands.append(command);receipt=store.step(command)
        if not receipt['applied']:raise ValueError('Source-bound device command refused')
        receipts.append(receipt)
    restored=DurableStorageStore(output/'plant','bound.sqlite.oracle.v1');closing=restored.observe()
    prior=restored.export();replay=restored.step(commands[0]);exactly_once=replay['replayed'] is True and restored.export()==prior
    journal_path=output/'journal.json';journal_path.write_text(json.dumps(prior,indent=2)+'\n');journal_path.chmod(0o600)
    (output/'device-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n');(output/'device-receipts.json').chmod(0o600)
    if projection_factory is None:
        with (output/'projection.json').open('w') as out,(output/'projection.log').open('w') as err:
            projection=subprocess.run(['node',str(ROOT/'tools/run_bound_storage_opening.mjs'),'--evaluate-journal',str(journal_path)],stdout=out,stderr=err,timeout=120)
        if projection.returncode:raise ValueError('Initialized journal projection refused; retained stderr')
        value=json.loads((output/'projection.json').read_text())
    else:
        if not callable(projection_factory):raise ValueError('Explicit trusted projection callback required')
        value=projection_factory(deepcopy(prior),output)
        (output/'projection.json').write_text(json.dumps(value,indent=2)+'\n');(output/'projection.json').chmod(0o600)
    if value.get('providerAcquisition') not in {'IN_MEMORY_PREDECLARED_SYNTHETIC_FIXTURE_NOT_NETWORK','ACTUAL_PINNED_MTLS_SYNTHETIC_FACTOR_PROVIDER'}:raise ValueError('Unknown provider acquisition mode')
    r=value['allocation']
    def q(x):return F(int(x['numerator']),int(x['denominator']))
    # Declared generic opening: four 1 kWh charges at eta .9 and 100 g/kWh.
    energy=F(4)*F('0.9');mass=F(400);charged=F(0);delivered=F(0);charge_loss=F(0);discharge_loss=F(0)
    for power in [F(-1),F(1),F(0),F(-2)]:
        ac=abs(power)*F(1,4)
        if power<0:
            mass+=ac*100;charged+=ac;charge_loss+=ac*(1-F('0.9'));energy+=ac*F('0.9')
        elif power>0:
            removed=ac/F('0.8');allocated=mass*removed/energy;mass-=allocated;delivered+=allocated;discharge_loss+=removed-ac;energy-=removed
    checks={'openingEnergyShared':F(opening['storedEnergyKWh'])==q(r['openingStoredKWh'])==F('3.6'),
            'openingCarbonFromSameProfile':F(opening['openingInitialization']['carriedGCO2e'])==q(r['openingCarriedGCO2e'])==400,
            'openingWireSnapshotBound':opening['blockHex']==json.loads(raw)['meterEndpoint']['blockHex'],
            'actualDeviceClosingEnergy':F(closing['storedEnergyKWh'])==q(r['lastAppliedStoredKWh'])==energy,
            'carriedMassOracle':q(r['remainingCarriedGCO2e'])==mass,'deliveredMassOracle':q(r['deliveredAllocatedGCO2e'])==delivered,
            'conversionLossOracle':q(r['chargeConversionLossKWh'])==charge_loss and q(r['dischargeConversionLossKWh'])==discharge_loss,
            'sourceMassAllocatedOnce':q(r['openingCarriedGCO2e'])+q(r['newChargeAllocatedGCO2e'])==q(r['remainingCarriedGCO2e'])+q(r['deliveredAllocatedGCO2e']),
            'sqliteRestartAndReplayExactlyOnce':exactly_once,'requestBoundSyntheticFactors':r['sourceImportAccounting']['factorRequestBound'] is True,
            'noAuthority':r['domainAdmission'] is False and r['operationallyAuthorized'] is False and r['controlAction']=='DENY',
            'providerEvaluationDidNotMutatePlant':restored.export()==prior,'listedSourcesUnchanged':pins()==before}
    report={'kind':'ACTUAL_SQLITE_BOUND_DEVICE_OPENING_AND_CARBON_NOT_ACCEPTANCE','result':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'sourceSHA256':before,
            'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),'machinesCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
            'journalSHA256':hashlib.sha256(journal_path.read_bytes()).hexdigest(),'projectionSHA256':hashlib.sha256((output/'projection.json').read_bytes()).hexdigest(),
            'runtime':{'python':sys.version,'node':subprocess.check_output(['node','--version'],text=True).strip()},
            'providerAcquisition':value['providerAcquisition'],'engineeringReview':'PENDING','authenticatedOpeningHandoff':False,'openingHandoffEvidenceSHA256':opening['openingInitialization'].get('handoffEvidenceSHA256'),
            'fullAcceptanceCasesRun':0,'physicalCertification':False,'domainAdmission':False,'controlAction':'DENY'}
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n');(output/'report.json').chmod(0o600)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=run(a.output);print(json.dumps(result,indent=2));raise SystemExit(result['result']!='PASS')
