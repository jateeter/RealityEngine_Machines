#!/usr/bin/env python3
"""Independent closed-form fixture oracle; not storage acceptance or approval."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def verify():
    result=subprocess.run(['node',str(ROOT/'tools/evaluate_storage_carbon.mjs'),str(ROOT/'assets/storage-carbon-loss-allocation.json')],capture_output=True,text=True,timeout=30,check=True)
    if len(result.stdout)>1048576:raise ValueError('Arithmetic result exceeded bound')
    record=json.loads(result.stdout)
    def quantity(key):
        value=record[key]
        return F(int(value['numerator']),int(value['denominator']))
    # Independently declared generic fixture: 0.9 kWh at 100 g/kWh and
    # 1 kWh at 400 g/kWh charge the pool; a separate 0.1 kWh is auxiliary use.
    charge=F('0.9')+1;mass=F('0.9')*100+400;stored=F('0.81')+F('0.8')
    idle=F('0.805');idle_mass=mass*idle/stored;delivery=F('0.644');delivery_mass=mass-idle_mass
    checks={
        'sourceMassAllocatedOnce':quantity('totalSourceAllocatedGCO2e')==mass+10==500,
        'idleCarriesProRataMass':quantity('idleAllocatedGCO2e')==idle_mass,
        'auxiliaryHasSeparateMass':quantity('auxiliaryAllocatedGCO2e')==10,
        'deliveredMass':quantity('deliveredAllocatedGCO2e')==delivery_mass,
        'deliveredIntensity':quantity('deliveredIntensityGCO2ePerKWh')==delivery_mass/delivery,
        'energyConservation':charge+F('0.1')==delivery+quantity('chargeConversionLossKWh')+quantity('dischargeConversionLossKWh')+idle+quantity('auxiliaryImportedKWh'),
        'emissionsConservation':quantity('totalSourceAllocatedGCO2e')==quantity('deliveredAllocatedGCO2e')+quantity('idleAllocatedGCO2e')+quantity('auxiliaryAllocatedGCO2e')+quantity('remainingCarriedGCO2e'),
        'emptyPoolNoCarbon':quantity('remainingStoredKWh')==quantity('remainingCarriedGCO2e')==0,
        'noNewInventoryEmissions':record['additionalInventoryEmissions'] is False,
        'noAuthority':record['controlAction']=='DENY' and record['behavioralCasesRun']==0}
    files=['tools/evaluate_storage_carbon.mjs','tools/build_storage_carbon.py','tools/verify_storage_loss_oracle.py','assets/storage-carbon-loss-allocation.json','assets/import-carbon-ledger.json']
    return {'kind':'ACTUAL_DRAFT_STORAGE_LOSS_ARITHMETIC_NOT_ACCEPTANCE','result':'PASS' if all(checks.values()) else 'FAIL',
            'checks':checks,'oracle':'Independent Python Fraction closed-form generic fixture oracle',
            'runtime':{'python':sys.version,'node':subprocess.check_output(['node','--version'],text=True).strip()},
            'sourceSHA256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files},
            'rawResultSHA256':hashlib.sha256(result.stdout.encode()).hexdigest(),
            'engineeringReview':'PENDING','openingInventory':'KNOWN_EMPTY_SYNTHETIC_ONLY',
            'fullAcceptanceCasesRun':0,'realProviderOrDeviceJoin':False,'domainAdmission':False,'controlAction':'DENY'}


if __name__=='__main__':
    report=verify();print(json.dumps(report,indent=2));raise SystemExit(report['result']!='PASS')
