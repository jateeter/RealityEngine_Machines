#!/usr/bin/env python3
"""Portable prepared-contract integrity; no SDK probe, enrollment or execution."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'docs/handoffs/energy-infrastructure/ac01-current-execution-review-contract.json'
ARCHIVED_SOURCE=ROOT/'docs/handoffs/energy-infrastructure/ac01-prepared-contract-archived-source.json'
PREFIX='machine_factory/domains/energyInfrastructure/'


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()


def archived_package(value, root):
    """Resolve the immutable preparation package; never current execution authority."""
    receipt=json.loads((root/ARCHIVED_SOURCE.relative_to(ROOT)).read_text())
    if (receipt['scope']!='ARCHIVED_INTEGRITY_ONLY_NOT_CURRENT_EXECUTION' or
            receipt['preparedPacketCanonicalSHA256']!=sha(canonical(value))):
        raise ValueError('Archived preparation packet binding differs')
    commit=receipt['sourceCommit']
    if len(commit)!=40 or any(c not in '0123456789abcdef' for c in commit):
        raise ValueError('Invalid archived preparation source commit')
    subprocess.run(['git','-c','core.fsmonitor=false','merge-base','--is-ancestor',commit,'HEAD'],cwd=root,check=True)
    raw=subprocess.check_output(['git','-c','core.fsmonitor=false','archive',commit,PREFIX],cwd=root)
    files={}
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        manifest_raw=archive.extractfile(PREFIX+'asset-manifest.json').read()
        manifest=json.loads(manifest_raw)
        if sha(manifest_raw)!=receipt['assetManifestSHA256'] or sha(manifest_raw)!=value['factoryAssetManifestSHA256']:
            raise ValueError('Archived preparation manifest differs')
        recorded={entry['path'] for entry in manifest['files']}
        actual={member.name[len(PREFIX):] for member in archive.getmembers()
                if member.isfile() and member.name.startswith(PREFIX)
                and member.name[len(PREFIX):] not in {'asset-manifest.json','verification-summary.json'}
                and Path(member.name).name!='.DS_Store' and '__pycache__' not in Path(member.name).parts
                and Path(member.name).suffix!='.pyc'}
        if len(recorded)!=len(manifest['files']) or actual!=recorded:
            raise ValueError('Archived preparation file set differs')
        for entry in manifest['files']:
            member=archive.getmember(PREFIX+entry['path'])
            if not member.isfile():raise ValueError('Archived preparation asset is not a regular file')
            data=archive.extractfile(member).read()
            if sha(data)!=entry['sha256'] or len(data)!=entry['bytes']:
                raise ValueError('Archived preparation asset differs: '+entry['path'])
            files[entry['path']]=data
    return manifest_raw,files,commit


def verify(value,root=ROOT,*,archived=False):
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
    current_raw=(domain/'asset-manifest.json').read_bytes();current_manifest=json.loads(current_raw)
    inventory=runpy.run_path(str(domain/'tools/seal_assets.py'))['inventory'](domain)
    require(current_manifest==inventory,'Actual source inventory differs')
    if archived:
        manifest_raw,files,source_commit=archived_package(value,root)
        source_bytes=lambda rel:files[rel]
    else:
        manifest_raw=current_raw;source_commit=None
        source_bytes=lambda rel:(domain/rel).read_bytes()
    manifest=json.loads(manifest_raw)
    require(sha(manifest_raw)==value['factoryAssetManifestSHA256'] and len(manifest['files'])==value['factoryAssetCount'],'Sealed source package differs')
    pins={'asset-manifest.json':sha(manifest_raw),**{r['path']:r['sha256'] for r in manifest['files']}}
    require(sha(canonical(pins))==contract['packageSHA256'],'Contract source-byte binding differs')
    status=json.loads(source_bytes('acceptance/ac01-current-owner-review-status.json'))
    require(status==value['ownerWorkflowReviewStatus'] and sha(canonical(status))==value['ownerWorkflowReviewStatusSHA256'],'Current owner decisions differ')
    require(status['ownerWorkflowDecisionsRecorded']==7 and status['pendingWorkflowProofReviews']==[],'Seven scoped owner responses required')
    require(status['executionAuthorized'] is False and overlay['caseStatus']=='NOT_RUN','Owner proof cannot promote case/authority')
    policy_raw=source_bytes('acceptance/ac01-complete-review-policy.json')
    require(sha(policy_raw)==value['defaultReviewPolicySHA256'] and json.loads(policy_raw)['reviewers']=={},'Default reviewer enrollment changed')
    voters=runpy.run_path(str(root/'scripts/voting_set.py'))['VOTING_RUNTIMES']
    require(contract['runtimeInputs']['voters']==list(voters) and contract['profile']=='AC01_COMPLETE_FIVE_VOTER_V1','Pinned five-voter profile differs')
    require(value['runtimeInputClass']=='PINNED_REFERENCE_NATIVE_CORES_NOT_CURRENT_DEPLOYED_RELEASE_QUALIFICATION','Unsupported runtime qualification')
    require(value['requiredNextGate']=='OPERATOR_REVIEW_TRUST_ENROLLMENT_AND_FRESH_SIGNED_EXACT_EXECUTION_DECISION','Signed review gate omitted')
    require(value['verificationScope']=='SOURCE_AND_PREPARED_CONTRACT_INTEGRITY_NOT_CURRENT_RUNTIME_REVALIDATION_OR_APPROVAL','Integrity verification is not runtime approval')
    return {'result':'PASS','checks':checks,'verification':value['verificationScope'],
            'archivedIntegrityOnly':archived,'sourceCommit':source_commit,
            'currentExecutionAuthority':False,'executionAuthorized':False,'domainAdmission':False}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archived',action='store_true',help='Check recorded source only; cannot authorize current signing or execution')
    args=parser.parse_args()
    print(json.dumps(verify(json.loads(PACKET.read_text()),archived=args.archived)))
