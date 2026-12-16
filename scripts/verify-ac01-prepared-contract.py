#!/usr/bin/env python3
"""Portable prepared-contract integrity; no SDK probe, enrollment or execution."""
import hashlib
import json
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'docs/handoffs/energy-infrastructure/ac01-current-execution-review-contract.json'
PREFIX='machine_factory/domains/energyInfrastructure/'


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()


def verify(value,root=ROOT):
    root=Path(root);domain=root/PREFIX;checks=0
    def require(ok,message):
        nonlocal checks
        if not ok:raise ValueError(message)
        checks+=1
    require(value['kind']=='AC01_PREPARED_EXECUTION_CONTRACT_REVIEW_PACKET_NOT_AUTHORIZATION','Wrong prepared packet')
    require(value['preparationStatus']=='REVIEW_CONTRACT_PREPARED_NOT_AUTHORIZED' and value['preparationExitCode']==2,'Preparation is not authorization')
    raw=json.dumps(value)
    require('/Users/' not in raw and '/private/' not in raw and 'PRIVATE KEY' not in raw,'Private material published')
    for flag in ['privateRuntimePathsPublished','workDirectoryCreated','executionAuthorized','completeCaseExecuted',
                 'caseAccepted','signingAuthorityEnrolled','signedCertificateIssued','independentReviewCompleted','domainAdmission']:
        require(value[flag] is False,'Preparation cannot promote '+flag)
    require(value['nativeWorkersStarted']==0 and value['adapterCalls']==0,'Preparation performed runtime work')
    prepared=value['preparedReviewContract'];contract=prepared['contract'];overlay=prepared['overlay']
    require(prepared['executionAuthorized'] is False,'Prepared contract grants authority')
    require(contract['kind']=='AC01_COMPLETE_EXECUTION_CONTRACT' and contract['scope']=='PINNED_NOMINAL_FIVE_STEP_SIMULATION','Wrong execution scope')
    require(sha(canonical(contract))==prepared['contractSHA256'],'Contract digest differs')
    require(contract['criteria']==[r['id'] for r in overlay['criteria']] and len(contract['criteria'])==10,'Ten exact criteria required')
    require(contract['overlaySHA256']==overlay['overlaySHA256'] and contract['conditionsSHA256']==sha(canonical(overlay['conditions'])),'Review/condition join differs')
    for flag in ['automaticRetryAllowed','baselineMutationAllowed','physicalEquipmentQualified','deployedQuorumQualified']:
        require(contract[flag] is False,'Contract cannot promote '+flag)
    manifest_raw=(domain/'asset-manifest.json').read_bytes();manifest=json.loads(manifest_raw)
    inventory=runpy.run_path(str(domain/'tools/seal_assets.py'))['inventory'](domain)
    require(manifest==inventory,'Actual source inventory differs')
    require(sha(manifest_raw)==value['factoryAssetManifestSHA256'] and len(manifest['files'])==value['factoryAssetCount'],'Sealed source package differs')
    pins={'asset-manifest.json':sha(manifest_raw),**{r['path']:r['sha256'] for r in manifest['files']}}
    require(sha(canonical(pins))==contract['packageSHA256'],'Contract source-byte binding differs')
    status=json.loads((domain/'acceptance/ac01-current-owner-review-status.json').read_text())
    require(status==value['ownerWorkflowReviewStatus'] and sha(canonical(status))==value['ownerWorkflowReviewStatusSHA256'],'Current owner decisions differ')
    require(status['ownerWorkflowDecisionsRecorded']==7 and status['pendingWorkflowProofReviews']==[],'Seven scoped owner responses required')
    require(status['executionAuthorized'] is False and overlay['caseStatus']=='NOT_RUN','Owner proof cannot promote case/authority')
    policy_raw=(domain/'acceptance/ac01-complete-review-policy.json').read_bytes()
    require(sha(policy_raw)==value['defaultReviewPolicySHA256'] and json.loads(policy_raw)['reviewers']=={},'Default reviewer enrollment changed')
    voters=runpy.run_path(str(root/'scripts/voting_set.py'))['VOTING_RUNTIMES']
    require(contract['runtimeInputs']['voters']==list(voters) and contract['profile']=='AC01_COMPLETE_FIVE_VOTER_V1','Pinned five-voter profile differs')
    require(value['runtimeInputClass']=='PINNED_REFERENCE_NATIVE_CORES_NOT_CURRENT_DEPLOYED_RELEASE_QUALIFICATION','Unsupported runtime qualification')
    require(value['requiredNextGate']=='OPERATOR_REVIEW_TRUST_ENROLLMENT_AND_FRESH_SIGNED_EXACT_EXECUTION_DECISION','Signed review gate omitted')
    require(value['verificationScope']=='SOURCE_AND_PREPARED_CONTRACT_INTEGRITY_NOT_CURRENT_RUNTIME_REVALIDATION_OR_APPROVAL','Integrity verification is not runtime approval')
    return {'result':'PASS','checks':checks,'verification':value['verificationScope'],'executionAuthorized':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(verify(json.loads(PACKET.read_text()))))
