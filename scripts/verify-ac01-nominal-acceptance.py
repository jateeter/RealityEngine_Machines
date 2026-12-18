#!/usr/bin/env python3
"""Verify additive owner disposition and proposed scoped baseline; never apply it."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs/handoffs/energy-infrastructure'
RECEIPT=DOCS/'ac01-nominal-owner-acceptance-receipt.json'
PROPOSAL=DOCS/'ac01-nominal-baseline-receipt-proposal.json'
RESPONSE='Accept the observed run solely as nominal workflow proof, retaining the continuing conditions. Continue with the next step.'
SCOPE='PINNED_NOMINAL_FIVE_STEP_SIMULATION'
DECISION='ACCEPT_OBSERVED_COMPLETE_NOMINAL_WORKFLOW_PROOF_WITH_CONTINUING_CONDITIONS'
PUBLISHED='a253f5aba066a5af022f9159abd122d239dc0668'


def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()


def proposed_cases(baseline):
    return [{'id':row['id'],'originalStatus':row['status'],'generalAcceptanceStatus':row['status'],
             'proposedScopedStatus':'ACCEPTED_NOMINAL_WORKFLOW_PROOF_WITH_CONTINUING_CONDITIONS' if row['id']=='AC01' else row['status'],
             'resultReceipt':RECEIPT.name if row['id']=='AC01' else row['resultReceipt']}
            for row in baseline['cases']]


def verify(receipt,proposal):
    checks=0
    def require(ok,message):
        nonlocal checks
        if not ok:raise ValueError(message)
        checks+=1
    request_raw=(DOCS/'ac01-reviewed-nominal-run-acceptance-request.json').read_bytes();request=json.loads(request_raw)
    evidence_raw=(DOCS/request['evidencePath']).read_bytes();evidence=json.loads(evidence_raw);result=evidence['result']
    baseline_raw=(ROOT/'machine_factory/domains/energyInfrastructure/acceptance/cases.json').read_bytes();baseline=json.loads(baseline_raw)
    require(receipt['kind']=='AC01_EXPLICIT_OWNER_NOMINAL_WORKFLOW_ACCEPTANCE_RECEIPT','Wrong owner disposition kind')
    require(receipt['explicitUserResponse']==RESPONSE and receipt['responseChannel']=='DIRECT_USER_CHAT','Explicit owner response required')
    require(receipt['decision']==request['proposedDecision']==DECISION,'Nominal decision changed')
    require(receipt['scope']==request['scope']==SCOPE,'Accepted scope widened')
    require(receipt['reviewerPrincipal']==request['reviewerPrincipal']==result['admission']['reviewerPrincipal']=='john.teeter@urban.systems','Reviewer identity differs')
    require(receipt['reviewClass']==request['reviewClass']==result['admission']['reviewClass']=='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','Independent review inferred')
    require(receipt['acceptanceClass']=='NOMINAL_WORKFLOW_PROOF_ONLY','Acceptance class widened')
    require(receipt['caseAcceptedForNominalWorkflowProof'] is True,'Explicit nominal acceptance missing')
    for flag in ('unrestrictedCaseAcceptanceGranted','cryptographicAcceptanceSignatureProvided','conditionDispositionsChanged',
                 'canonicalAcceptanceBaselineChanged','independentEngineeringReviewEstablished','currentExecutionAuthorityGranted',
                 'independentCertification','domainAdmission'):
        require(receipt[flag] is False,'Owner receipt cannot promote '+flag)
    require(receipt['sourcePins']=={
        'acceptanceRequestSHA256':sha(request_raw),'evidenceSHA256':sha(evidence_raw),
        'resultCanonicalSHA256':sha(canonical(result)),
        'executionReviewDecisionSHA256':result['admission']['decisionSHA256'],
        'contractSHA256':result['contractSHA256'],'conditionsSHA256':result['contract']['conditionsSHA256'],
        'originalAcceptanceCaseBaselineSHA256':sha(baseline_raw)},'Exact evidence/condition/baseline pins required')
    require(request['evidenceSHA256']==sha(evidence_raw) and request['acceptanceCaseBaselineSHA256']==sha(baseline_raw),'Original request inputs changed')
    require(receipt['executionId']==request['executionId']==result['executionId'],'Execution identity differs')
    require(receipt['executedSourceCommit']==request['executedSourceCommit']==evidence['executionInputCommit'],'Executed source differs')
    require(receipt['acceptedEvidencePublishedAtCommit']==PUBLISHED,'Published reviewed evidence identity differs')
    subprocess.run(['git','merge-base','--is-ancestor',PUBLISHED,'HEAD'],cwd=ROOT,check=True)
    published=subprocess.check_output(['git','show',PUBLISHED+':docs/handoffs/energy-infrastructure/'+request['evidencePath']],cwd=ROOT)
    require(sha(published)==sha(evidence_raw),'Published evidence was rewritten')
    require(receipt['continuingConditions']['conditionsSHA256']==result['contract']['conditionsSHA256']
            and receipt['continuingConditions']['waivedConditionIds']==[]
            and receipt['continuingConditions']['firstWindowRecoveryScopeWidened'] is False,'Continuing conditions waived or recovery widened')
    require(receipt['priorReviewerStatementSource']=={
        'evidencePath':request['evidencePath'],'signedExecutionReviewDecisionSHA256':result['admission']['decisionSHA256'],
        'attribution':'PRIOR_SIGNED_AUTHOR_OWNER_COMPETENCE_CONFLICT_AND_PURPOSE_NOT_NEW_CREDENTIAL_TESTIMONY'},'Reviewer statement provenance differs')
    require(proposal['kind']=='AC01_SCOPED_NOMINAL_BASELINE_RECEIPT_PROPOSAL_NOT_APPLIED','Wrong baseline proposal kind')
    require(proposal['status']=='PROPOSED_NOT_APPLIED' and proposal['scope']==SCOPE,'Proposal silently applied or widened')
    require(proposal['ownerAcceptanceReceiptPath']==RECEIPT.name and proposal['ownerAcceptanceReceiptSHA256']==sha(canonical(receipt)),'Owner receipt/proposal join differs')
    require(proposal['sourceAcceptanceCaseBaselineSHA256']==sha(baseline_raw),'Proposal base is stale')
    require(len(baseline['cases'])==43 and len({row['id'] for row in baseline['cases']})==43,'Original 43-case inventory required')
    require(all(row['status']=='NOT_RUN' for row in baseline['cases']),'Canonical acceptance status changed')
    require(proposal['cases']==proposed_cases(baseline),'Only AC01 scoped disposition may change; preserve all other rows')
    require(proposal['summary']=={'inventoryCases':43,'acceptedNominalWorkflowProofCases':1,
        'otherCasesNotExecutedByThisProposal':42,'generalAcceptancePassesAdded':0},'Broader pass count inferred')
    for flag in ('canonicalBaselineApplied','caseBaselineUpdated','conditionDispositionsChanged','currentExecutionAuthorityGranted','independentCertification','domainAdmission'):
        require(proposal[flag] is False,'Baseline proposal cannot promote '+flag)
    nominal=runpy.run_path(str(ROOT/'scripts/verify-ac01-nominal-run.py'))
    verified=nominal['verify'](evidence)
    require(verified['completeCaseExecuted'] is True and verified['caseAccepted'] is False,'Run/owner disposition must remain separate')
    return {'result':'PASS','checks':checks,'signedRunEvidenceChecks':verified['checks'],
        'caseAcceptedForNominalWorkflowProof':True,'proposalIsPreApplicationSnapshot':True,'canonicalBaselineChanged':False,
        'currentExecutionAuthority':False,'independentCertification':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(verify(json.loads(RECEIPT.read_text()),json.loads(PROPOSAL.read_text()))))
