#!/usr/bin/env python3
"""Archived TEST_ONLY admission control flow; never production approval."""
import hashlib
import json
import runpy
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'docs/handoffs/energy-infrastructure/ac01-test-only-admission-evidence.json'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def verify(value):
    checks=0
    def require(ok,message):
        nonlocal checks
        if not ok:raise ValueError(message)
        checks+=1
    require(value['kind']=='ENERGY_INFRASTRUCTURE_TEST_ONLY_ADMISSION_REHEARSAL_EVIDENCE','Wrong rehearsal evidence')
    require(value['approvalContext']=='TEST_ONLY','Production context cannot use rehearsal')
    require(value['verification']=='RECORDED_TEST_ONLY_CONTROL_FLOW_INTEGRITY_NOT_REEXECUTION_OR_PRODUCTION_APPROVAL','Unsupported verification claim')
    raw=json.dumps(value)
    require('/Users/' not in raw and '/private/' not in raw and 'PRIVATE KEY' not in raw,'Private paths/material published')
    for flag in ('productionApproval','actualNativeParityPerformedByRehearsal','independentReviewPerformed',
                 'productionDomainAdmitted','productionTagOrReleasePublished','sourceChangedByRehearsal',
                 'liveEnginesStarted','trustPolicyChanged','privateSigningKeyAccessed','domainAdmission','independentCertification'):
        require(value[flag] is False,'Rehearsal cannot promote '+flag)
    commit=value['sourceCandidateCommit']
    require(len(commit)==40 and all(c in '0123456789abcdef' for c in commit),'Invalid executed source commit')
    subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    def blob(path):return subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)
    summary=value['summary'];domain='energy-infrastructure'
    require(summary['sourceCandidateCommit']==commit and summary['domain']==domain,'Source/domain differs')
    require(summary['productionWorkflowScriptSHA256']==sha(blob('scripts/domain-approval/approval.py')),'Production workflow bytes differ')
    require(summary['testHarnessSHA256']==sha(blob('scripts/domain-approval/rehearsal.py')),'Test adapter bytes differ')
    require(value['sourceCanonicalDomainEntry']=='ABSENT' and domain not in json.loads(blob('domains/domain-manifest.json'))['domains'],'Source admission inferred')
    require(value['sourceFactoryAssetManifestSHA256']==sha(blob('machine_factory/domains/energyInfrastructure/asset-manifest.json')),'Factory package differs')
    candidates=value['sourceCandidateFiles']
    require(len(candidates)==summary['candidateMachineCount']==1,'This run covers one factory extension candidate')
    for path,pin in candidates.items():
        require(path.startswith('machine_factory/domains/energyInfrastructure/candidate-machines/ENI_') and sha(blob(path))==pin,'Candidate substituted or legacy clones promoted')
    waiver_raw=blob(value['operatorWaiverPath']);waiver=json.loads(waiver_raw)
    require(sha(waiver_raw)==value['sourceOperatorWaiverSHA256'],'Source waiver bytes differ')
    rendered=(json.dumps(waiver,indent=2,sort_keys=True)+'\n').encode()
    require(sha(rendered)==value['operatorWaiverSHA256']==summary['operatorWaiverSHA256']==value['rawArtifactSHA256']['positive/operator-waiver.json'],'Consumed waiver copy differs')
    require(waiver['domain']==domain and waiver['approvalContext']=='TEST_ONLY' and waiver['productionApproval'] is False,'Waiver scope widened')
    require(waiver['independentSignoff']==summary['independentSignoff']=='WAIVED_BY_OPERATOR_FOR_WORKFLOW_TEST','Independent signoff falsely asserted')
    linked=waiver['linkedNominalBaseline']
    require(sha(blob(linked['path']))==linked['sha256'] and linked['notAReplacementForAdmissionStageNativeEvidence'] is True,'Prior native proof substituted for fixture-stage evidence')
    require(summary['state']=='TEST_WORKFLOW_COMPLETE' and summary['approvalContext']=='TEST_ONLY' and summary['productionApproval'] is False,'Test completion promoted')
    require(summary['stages']==['PREPARED_PENDING_GITHUB_REVIEW','SUBMITTED_PENDING_GITHUB_REVIEW','APPROVED_MERGED'],'Missing workflow transition')
    require(summary['sourceManifestStatus']=='ABSENT_FACTORY_ONLY_NOT_ADMITTED' and summary['testManifestStatus']=='accepted','Source/fixture manifests confused')
    require(summary['candidateSourceBasis']=='FACTORY_EXTENSION_CANDIDATE_NOT_LEGACY_ENERGY_CLONES','Candidate basis widened')
    require(summary['productionCandidateUnchanged'] is True and summary['productionFindingClosures']==0,'Source findings/admission changed')
    require(summary['testFindingApprovals']==0 and summary['testDocumentApprovals']==0,'Unreviewed domain documents approved')
    require(summary['actualNativeParity']=='NOT_RUN' and summary['actualGitHubApprovalOrRelease']=='NOT_PUBLISHED'
            and summary['managerLiveLoadVerification']=='NOT_RUN_TEST_MANIFEST_ONLY','Fixture stages relabeled as actual integrations')
    events=value['positiveEvents']
    require(len(events)==summary['fixtureGateEventCount']==46 and all(e['exitCode']==0 and e['evidenceClass']=='WORKFLOW_FIXTURE' for e in events),'Successful fixture events missing or promoted')
    for case,rows in [('positive',events),('negative-domain-reasoning',value['negative']['events'])]:
        for event in rows:
            require(event['logSHA256']==value['rawArtifactSHA256'][case+'/test-run/'+event['log']],'Original log commitment differs')
    scopes=value['fixtureScopeReceipts']
    require(len(scopes)==summary['fixtureScopeCount']==2 and {s['scope'] for s in scopes}=={'domain:'+domain,'corpus:'+domain},'Scope fixture coverage differs')
    canonical={ 'domains/'+domain+'/'+Path(p).name:pin for p,pin in candidates.items() }
    voters=runpy.run_path(str(ROOT/'scripts/voting_set.py'))['VOTING_RUNTIMES']
    for scope in scopes:
        require(scope['domain']==domain and scope['testedMachines']==canonical,'Scope candidate inventory differs')
        require(scope['engines']==list(voters),'Fixture voter profile differs')
        require(scope['evidenceClass']=='WORKFLOW_FIXTURE' and scope['productionApproval'] is False,'Synthetic parity promoted')
        require(scope['result']=='PASS' and set(scope['checks'].values())=={'PASS'},'Fixture control flow incomplete')
    approval=value['fixtureApproval']
    require(approval['state']=='APPROVED_MERGED' and approval['approvalContext']=='TEST_ONLY' and approval['productionApproval'] is False,'Fixture finalization promoted')
    require(approval['domain']==domain and approval['version']==summary['version'] and approval['candidateMachines']==canonical,'Fixture approval candidate differs')
    require(approval['tag']==summary['localTestTag'] and approval['tag'].startswith('domain/'+domain+'/v0.0.0-workflow-test.run'),'Non-test tag inferred')
    for name in ('machinesPR','ciPR'):
        pr=approval[name]
        require(pr['state']=='MERGED' and pr['approvalContext']=='TEST_ONLY' and pr['productionApproval'] is False,'Real forge approval inferred')
        require(all(r['state']=='WAIVED_FOR_WORKFLOW_TEST' and r['independentReviewPerformed'] is False
                    and r['operatorWaiverSHA256']==value['operatorWaiverSHA256'] for r in pr['approvalReviews']) and len(pr['approvalReviews'])==1,'Fictional independent reviewer approval')
    require(len(value['fixtureReleases'])==2 and all(r['forgeOperation']=='SIMULATED_RELEASE_CREATE' and r['remote']=='LOCAL_FIXTURE_ONLY'
            and r['approvalContext']=='TEST_ONLY' and r['productionApproval'] is False for r in value['fixtureReleases']),'Release fixtures promoted')
    negative=value['negative'];failed=negative['events']
    require(negative['state']=='FAILED_NOT_APPROVED' and negative['approvalContext']=='TEST_ONLY' and negative['productionApproval'] is False,'Negative gate failure lost')
    require(len(failed)==32 and all(e['exitCode']==0 for e in failed[:-1]) and failed[-1]['exitCode']==7
            and failed[-1]['step']=='FIXTURE-INTENTIONAL-FAILURE-domain-reasoning','Failure was bypassed or replayed')
    require(negative['approvalReceiptExists'] is False and negative['forgeReleaseRecords']==0,'Failed rehearsal finalized')
    refused=value['productionGateRefusals']
    require({r['case'] for r in refused}=={'production-state','domain:'+domain,'corpus:'+domain,'production-finalize'}
            and all(r['result']=='REJECTED' and r['reason'] for r in refused),'Production boundary refusal missing')
    require([(r['case'],r['exitCode']) for r in value['executionResults']]==[('positive',0),('negative-domain-reasoning',1)],'Actual command outcomes differ')
    return {'result':'PASS','checks':checks,'workflowRehearsalComplete':True,'actualNativeParity':'NOT_RUN_BY_REHEARSAL',
            'productionApproval':False,'independentCertification':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(verify(json.loads(EVIDENCE.read_text()))))
