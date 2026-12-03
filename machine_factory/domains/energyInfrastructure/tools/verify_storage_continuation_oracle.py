#!/usr/bin/env python3
"""Independent generic opening-inventory oracle, not physical or provider approval."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
FILES=['tools/evaluate_storage_continuation.mjs','tools/evaluate_storage_carbon.mjs','tools/build_storage_continuation.py','tools/verify_storage_continuation_oracle.py','assets/storage-carbon-opening-history.json','assets/storage-carbon-continuation.json','assets/import-carbon-ledger.json']


def pins():return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES}


def verify():
    before=pins()
    run=subprocess.run(['node',str(ROOT/'tools/evaluate_storage_continuation.mjs'),str(ROOT/'assets/storage-carbon-continuation.json')],capture_output=True,text=True,timeout=30,check=True)
    if len(run.stdout)>1048576:raise ValueError('Continuation result size exceeded')
    record=json.loads(run.stdout)
    def q(value):return F(int(value['numerator']),int(value['denominator']))
    opening_energy=F('0.9')+F('0.8');opening_mass=F(100)+400
    idle=F('0.17');idle_mass=opening_mass*idle/opening_energy
    withdrawn=F('0.765');delivered=F('0.612')
    delivered_mass=(opening_mass-idle_mass)*withdrawn/(opening_energy-idle)
    closing_energy=opening_energy-idle-withdrawn;closing_mass=opening_mass-idle_mass-delivered_mass
    opening=record['openingInventory'];period=record['period'];closing=record['closingInventory']
    checks={'openingEnergyFromChargingHistory':q(opening['storedKWh'])==opening_energy,'openingMassFromChargingHistory':q(opening['carriedGCO2e'])==opening_mass,
            'idleMass':q(period['idleAllocatedGCO2e'])==idle_mass,'deliveredMass':q(period['deliveredAllocatedGCO2e'])==delivered_mass,
            'deliveredIntensity':q(period['deliveredIntensityGCO2ePerKWh'])==delivered_mass/delivered,
            'closingInventory':q(closing['storedKWh'])==closing_energy and q(closing['carriedGCO2e'])==closing_mass,
            'periodEnergyConserved':opening_energy==q(period['deliveredAcKWh'])+q(period['dischargeConversionLossKWh'])+q(period['idleLossKWh'])+q(closing['storedKWh']),
            'periodMassConserved':opening_mass==q(period['deliveredAllocatedGCO2e'])+q(period['idleAllocatedGCO2e'])+q(closing['carriedGCO2e']),
            'historyBytesBound':record['openingHistorySHA256']==before['assets/storage-carbon-opening-history.json'],
            'noPhysicalOrApprovalClaim':record['physicalOpeningStateVerified'] is False and record['historyHashIsApproval'] is False and record['domainAdmission'] is False and record['controlAction']=='DENY',
            'sourceInputsUnchanged':pins()==before}
    return {'kind':'ACTUAL_DRAFT_STORAGE_OPENING_LINEAGE_ARITHMETIC_NOT_ACCEPTANCE','result':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
            'oracle':'Independent closed-form Python Fraction evaluation of declared generic charge history and current withdrawals',
            'sourceSHA256':before,'rawResultSHA256':hashlib.sha256(run.stdout.encode()).hexdigest(),
            'runtime':{'python':sys.version,'node':subprocess.check_output(['node','--version'],text=True).strip()},
            'engineeringReview':'PENDING','physicalOpeningStateVerified':False,'realProviderOrDeviceJoin':False,'fullAcceptanceCasesRun':0,'domainAdmission':False,'controlAction':'DENY'}


if __name__=='__main__':
    result=verify();print(json.dumps(result,indent=2));raise SystemExit(result['result']!='PASS')
