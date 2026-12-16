#!/usr/bin/env python3
"""Record an accepted workflow-proof baseline; never edit canonical cases or trust."""
import argparse
import json
from pathlib import Path
import runpy

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-nominal-acceptance.py')))
TARGET=API['DOCS']/'ac01-nominal-workflow-proof-baseline.json'


def build(receipt,proposal):
    API['verify'](receipt,proposal)
    return {'kind':'AC01_APPLIED_SCOPED_NOMINAL_WORKFLOW_PROOF_BASELINE',
        'status':'APPLIED_TO_SEPARATE_NOMINAL_WORKFLOW_PROOF_BASELINE',
        'scope':API['SCOPE'],'acceptanceClass':'NOMINAL_WORKFLOW_PROOF_ONLY',
        'applicationAuthority':'EXPLICIT_OWNER_ACCEPTANCE_AND_DIRECTION_TO_CONTINUE_WITH_NEXT_STEP',
        'ownerAcceptanceResponse':receipt['explicitUserResponse'],
        'ownerAcceptanceReceiptPath':API['RECEIPT'].name,
        'ownerAcceptanceReceiptSHA256':API['sha'](API['canonical'](receipt)),
        'baselineProposalPath':API['PROPOSAL'].name,
        'baselineProposalSHA256':API['sha'](API['canonical'](proposal)),
        'originalAcceptanceCaseBaselineSHA256':proposal['sourceAcceptanceCaseBaselineSHA256'],
        'acceptedExecutionId':receipt['executionId'],'contractSHA256':receipt['sourcePins']['contractSHA256'],
        'continuingConditionsSHA256':receipt['sourcePins']['conditionsSHA256'],
        'cases':[{**{k:v for k,v in row.items() if k!='proposedScopedStatus'},'scopedStatus':row['proposedScopedStatus']} for row in proposal['cases']],
        'summary':{'inventoryCases':43,'acceptedNominalWorkflowProofCases':1,'otherCasesNotExecutedByThisBaseline':42,'generalAcceptancePassesAdded':0},
        'scopedBaselineApplied':True,'canonicalAcceptanceBaselineChanged':False,
        'defaultTrustPolicyChanged':False,'conditionDispositionsChanged':False,
        'currentExecutionAuthorityGranted':False,'independentCertification':False,'domainAdmission':False}


def verify(receipt,proposal,value):
    expected=build(receipt,proposal)
    if value!=expected:raise ValueError('Scoped baseline must exactly match owner acceptance and proposal without broader effects')
    return {'result':'PASS','checks':1,'nominalWorkflowProofCasesAccepted':1,
        'scopedBaselineApplied':True,'canonicalAcceptanceBaselineChanged':False,
        'currentExecutionAuthority':False,'independentCertification':False,'domainAdmission':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    receipt=json.loads(API['RECEIPT'].read_text());proposal=json.loads(API['PROPOSAL'].read_text())
    if args.write:
        value=build(receipt,proposal)
        with TARGET.open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
    print(json.dumps(verify(receipt,proposal,json.loads(TARGET.read_text()))))


if __name__=='__main__':main()
