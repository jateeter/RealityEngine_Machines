#!/usr/bin/env python3
"""R08 read-only review-evidence chain audit; never issues acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HISTORICAL_SHA='f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def audit_assessment(root,decision,input_sha):
    root=Path(root);ref=decision['technicalAssessment'];raw=(root/ref['report']).read_bytes()
    if sha(raw)!=ref['reportSHA256']:raise ValueError('Assessment report hash differs: '+decision['id'])
    report=json.loads(raw);worksheet=root/('tools/review_ac01_'+decision['id'].lower()+'.py')
    if report['worksheetSHA256']!=sha(worksheet.read_bytes()):raise ValueError('Assessment worksheet changed: '+decision['id'])
    if report['inputSourcePinsSHA256']!=input_sha:raise ValueError('Assessment input pins differ: '+decision['id'])
    if report['completeCaseExecuted'] is not False or report['domainAdmission'] is not False:raise ValueError('Assessment promotes acceptance: '+decision['id'])
    for name,digest in report.get('additionalSourceHashes',{}).items():
        if sha((root/name).read_bytes())!=digest:raise ValueError('Assessment supplementary source changed: '+name)
    return {'id':decision['id'],'report':ref['report'],'reportSHA256':sha(raw),'worksheetSHA256':report['worksheetSHA256'],'reviewBriefSHA256':sha((root/(ref.get('document') or ref['brief'])).read_bytes()),'reportAndSourceIntegrity':'PASS','disposition':decision['disposition'],'automatedAssessmentIsIndependentApproval':False}


def validate_workplan(plan):
    if plan['completeRunnerAvailable'] is not False or plan['completeCaseExecuted'] is not False or plan['domainAdmission'] is not False:
        raise ValueError('Planning is not complete execution or admission')
    if plan['executionOrder']!=['R08-A%02d'%n for n in range(1,9)] or [x['id'] for x in plan['steps']]!=plan['executionOrder']:
        raise ValueError('Required acceptance gates missing or reordered')
    if plan['automaticRetryAllowed'] is not False or plan['signedCertificateIssued'] is not False:raise ValueError('Planning cannot grant replay or signing authority')


def assess(evidence,root=ROOT):
    root=Path(root);read=lambda p:json.loads((root/p).read_text())
    request=read('acceptance/ac01-engineering-review.json')
    for pin in request['sourcePins']:
        if sha((root/pin['path']).read_bytes())!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    input_sha=sha(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode())
    decisions=request['decisions']
    if [x['id'] for x in decisions]!=['R%02d'%i for i in range(1,9)]:raise ValueError('Eight engineering reviews required')
    rows=[audit_assessment(root,x,input_sha) for x in decisions[:7]]
    raw=Path(evidence).read_bytes()
    if sha(raw)!=HISTORICAL_SHA:raise ValueError('Historical report bytes differ')
    historical=json.loads(raw)
    if historical['completeCaseExecuted'] is not False or historical['executionStatus']!='BLOCKED_NOT_EXECUTED':raise ValueError('Historical partial evidence promoted')
    case=next(x for x in read('acceptance/cases.json')['cases'] if x['id']=='AC01')
    if case['status']!='NOT_RUN' or case['resultReceipt'] is not None:raise ValueError('Unexpected acceptance baseline promotion')
    plan=read('acceptance/ac01-r08-rerun-workplan.json');validate_workplan(plan)
    scenario=read('assets/ac01-dispatch-scenario.json')
    criteria=[{'id':c['id'],'historicalStatus':next(x['status'] for x in historical['criteria'] if x['id']==c['id']),'currentPartialLaneQualifiesCriterion':c['partialExecutionObservation'],'freshCompleteEvidenceRequired':True} for c in scenario['criteria']]
    return {'kind':'AC01_R08_EVIDENCE_CHAIN_REVIEW_NOT_INDEPENDENT_APPROVAL','worksheetSHA256':sha(Path(__file__).read_bytes()),'inputSourcePinsSHA256':input_sha,'reviewSourcePinsVerified':len(request['sourcePins']),'priorAssessmentIntegrity':rows,'historicalReportSHA256':HISTORICAL_SHA,'historicalEvidenceClass':'PARTIAL_NATIVE_EXECUTION_NOT_COMPLETE_ACCEPTANCE','criteria':criteria,'currentlyBlockedCriteria':[c['id'] for c in scenario['criteria'] if not c['partialExecutionObservation']],'pendingReviewerDecisions':[x['id'] for x in decisions if x['disposition']=='PENDING'],'reviewDecisionSnapshotSHA256':sha(json.dumps([{k:x.get(k) for k in ['id','disposition','reviewer','reviewedAt','rationale','conditions','decisionClass','conditionsStatus']} for x in decisions],sort_keys=True,separators=(',',':')).encode()),'r01DecisionClass':decisions[0].get('decisionClass'),'engineeringCompetenceEstablished':request['engineeringCompetenceEstablished'],'reviewerIndependenceAttestationRecorded':False,'completeRunnerAvailable':False,'readyForCompleteAcceptance':False,'technicalFinding':'INSUFFICIENT_EVIDENCE_FOR_COMPLETE_ACCEPTANCE','recommendedNextGate':'R08-A01_AND_R08-A02_PUBLICATION_AND_ACCOUNTABLE_DECISIONS','workplanSHA256':sha((root/'acceptance/ac01-r08-rerun-workplan.json').read_bytes()),'limitations':['Matching hashes prove byte consistency, not independent provenance or approval.','Different solvers share the same reduced-model assumptions; agreement is not physical validation.','Automated worksheet author is not the accountable independent reviewer.','No fresh complete native case, certificate or corpus admission is performed.'],'formalDisposition':'PENDING_INDEPENDENT_REVIEW','signedCertificateIssued':False,'completeCaseExecuted':False,'caseBaselineUpdated':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,required=True)
    print(json.dumps(assess(p.parse_args().evidence),indent=2))
