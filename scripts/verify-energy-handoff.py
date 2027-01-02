#!/usr/bin/env python3
"""Verify portable handoff bytes; never reads the original task directories."""
import hashlib,json,subprocess,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HANDOFF=ROOT/'docs/handoffs/energy-infrastructure'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def local(rel):
    path=(HANDOFF/rel).resolve()
    if not path.is_relative_to(HANDOFF.resolve()):raise ValueError('Unsafe handoff path')
    return path.read_bytes()
def r01_boundary_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r01-c02-boundary-evidence.json'
    assert rel in tracked,'R01 packet must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R01_C02_SOURCE_PINNED_BOUNDARY_PACKET_NOT_ACCEPTANCE'
    assert value['conditionDisposition']=='OPEN_ACCOUNTABLE_SCOPED_REVIEW_REQUIRED'
    for key in ['completeCaseExecuted','caseBaselineUpdated','reviewerDecisionRecorded','domainAdmission','operationallyAuthorized']:
        assert value[key] is False,'R01 supporting evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0;checks+=1
    rows=value['selectedGateRefusals']
    assert len(rows)==19 and len({r['id'] for r in rows})==19
    assert sum(r['id'].startswith('0:') for r in rows)==15
    for i in range(1,5):assert any(r['id']==str(i)+':changed-state' for r in rows)
    for row in rows:
        assert row['result']=='PASS' and row['plantUnchanged'] and row['relayUnchanged'] and row['utilityConsumptionUnchanged']
        assert row['commandPrepared'] is False and row['capabilityMinted'] is False and row['adapterCalls']==0
    steps=value['positiveNativeSteps']
    assert [r['step'] for r in steps]==list(range(5))
    assert [r['command']['storagePowerKw'] for r in steps]==['-4','-1','2','3','0']
    assert all(all(v is True for v in r['checks'].values()) for r in steps)
    assert value['nativeScope']['exitCode']==2 and value['nativeScope']['serviceStages']==['RETIRED']*5;checks+=1
    commit=value['executionInputCommit']
    subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(rel):return subprocess.check_output(['git','show',commit+':'+prefix+rel],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for name,sha in value['qualifierSourceSHA256'].items():
        assert name in {'run_ac01_dispatch.py','run_r01_native.py','r01_native_refusals.py'}
        assert digest(blob('tools/'+name))==sha;checks+=1
    assert value['qualifierSourceSHA256']['run_ac01_dispatch.py']==value['reviewedRunnerSHA256'];checks+=1
    disposition=json.loads((ROOT/'machine_factory/domains/energyInfrastructure/acceptance/ac01-r01-c02-owner-disposition.json').read_text())
    assert disposition['evidenceSHA256']==digest((ROOT/rel).read_bytes())
    assert disposition['nominalScopeAccepted'] is True and disposition['reviewClass']=='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT'
    for key in ['completeConditionClosureIssued','broaderOperatingEnvelopeAccepted','AC01Accepted','independentReviewCompleted','signedCertificateIssued','domainAdmission']:
        assert disposition[key] is False,'Scoped owner review cannot promote '+key
    checks+=1
    return checks

def r06_first_window_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-first-window-evidence.json'
    assert rel in tracked,'R06 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_FIRST_WINDOW_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and value['windowId']=='R06-F01'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'Prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and crash['sourceActive'] is False
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==0 and crash['intentExists'] is False
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid']
    assert inspection['serviceStage']=='PROVISIONED' and inspection['plantEventCount']==0
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved']:
        assert inspection[key] is True,'Missing stopped-scope evidence: '+key
    for key in ['intentExists','activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['orderAudit']['windows'][0]['applicability']=='REMAP_CURRENT_ORDER'
    assert value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    return checks

def r06_pre_intake_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-pre-intake-evidence.json'
    assert rel in tracked,'R06 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_PRE_INTAKE_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and value['windowId']=='R06-F02'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'Prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and crash['sourceActive'] is False
    assert crash['utilityConsumeBodyInvocations']==0
    assert crash['utilityState']=={'nextStep':0,'lastEvaluationMs':-1,'lastReceipt':None}
    assert crash['utilityNextStep']==0 and crash['plantEventCount']==0 and crash['intentExists'] is False
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid']
    assert inspection['serviceStage']=='PROVISIONED' and inspection['plantEventCount']==0
    for key in ['utilityUnconsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved']:
        assert inspection[key] is True,'Missing stopped-scope evidence: '+key
    for key in ['utilityConsumedPreserved','utilityReplayRefused','utilityReplayProbePerformed','intentExists','activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['utilityState']==crash['utilityState']
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['orderAudit']['windows'][0]['applicability']=='REMAP_CURRENT_ORDER'
    assert value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    regression=value['sharedCodeFirstWindowRegression']
    assert regression['executionInputCommit']==commit and regression['windowId']=='R06-F01'
    assert regression['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and regression['supervisorExitCode']==2
    assert regression['utilityNextStep']==1 and regression['plantEventCount']==0 and regression['utilityReplayRefused'] is True
    assert regression['serviceStage']=='PROVISIONED' and regression['serviceScopeStillBlocked'] is True;checks+=1
    return checks


def r06_action_pending_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-action-pending-evidence.json'
    assert rel in tracked,'F03 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_ACTION_PENDING_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F03' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F03 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='ACTION_PENDING_COMMITTED_BEFORE_INTENT_RESERVATION'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and crash['sourceActive'] is True
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==0
    assert crash['serviceStage']=='ACTION_PENDING' and crash['intentExists'] is True and crash['intentState']=='EMPTY'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==0
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACTION_PENDING' and inspection['plantEventCount']==0
    assert inspection['intentExists'] is True and inspection['intentState']=='EMPTY'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved']:
        assert inspection[key] is True,'Missing F03 stopped-state evidence: '+key
    for key in ['intentReserved','activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert [r['windowId'] for r in rows]==['R06-F01','R06-F02']
    for i,row in enumerate(rows):
        assert row['executionInputCommit']==commit and row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
        assert row['supervisorExitCode']==2 and row['ownerExitCode']==89 and row['plantEventCount']==0
        assert row['serviceStage']=='PROVISIONED' and row['serviceScopeStillBlocked'] is True
        assert row['utilityNextStep']==1-i and row['utilityReplayRefused'] is (i==0);checks+=1
    return checks

def r06_intent_pending_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-intent-pending-evidence.json'
    assert rel in tracked,'F04 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_INTENT_PENDING_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F04' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F04 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='INTENT_PENDING_COMMITTED_BEFORE_ADAPTER_ENTRY'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and crash['sourceActive'] is True
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==0
    assert crash['serviceStage']=='ACTION_PENDING' and crash['intentExists'] is True and crash['intentState']=='PENDING'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==crash['capabilityCalls']==1
    assert crash['adapterCalls']==0
    from hashlib import sha256
    command={'plantBindingSHA256':crash['servicePlantBindingSHA256'],'command':crash['serviceCommand']}
    command_sha=sha256(json.dumps(command,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert crash['intent']=={'commandSHA256':command_sha,'state':'PENDING','receiptSHA256':None}
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACTION_PENDING' and inspection['plantEventCount']==0
    assert inspection['intentExists'] is True and inspection['intentState']=='PENDING'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved','intentReserved','intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
        assert inspection[key] is True,'Missing F04 stopped-state evidence: '+key
    for key in ['activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['intentReservationsPerformedByInspector']==0
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    assert value['inspectionCppProvenance']['cppCommit']==value['referenceCommits']['cpp']
    assert value['inspectionCppProvenance']['cppWorktreeDirty'] is False
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert [r['windowId'] for r in rows]==['R06-F01','R06-F02','R06-F03']
    for row,step,stage,intent in zip(rows,[1,0,1],['PROVISIONED','PROVISIONED','ACTION_PENDING'],['ABSENT','ABSENT','EMPTY']):
        assert row['executionInputCommit']==commit and row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
        assert row['supervisorExitCode']==2 and row['ownerExitCode']==89 and row['plantEventCount']==0
        assert row['serviceStage']==stage and row['intentState']==intent and row['serviceScopeStillBlocked'] is True
        assert row['utilityNextStep']==step and row['utilityReplayRefused'] is (step==1);checks+=1
    return checks

def r06_plant_committed_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-plant-committed-evidence.json'
    assert rel in tracked,'F04 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_PLANT_COMMITTED_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F05' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F04 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='PLANT_COMMITTED_BEFORE_INTENT_ACK_BODY'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and type(crash['sourceActive']) is bool
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==1
    assert crash['serviceStage']=='ACTION_PENDING' and crash['intentExists'] is True and crash['intentState']=='PENDING'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==crash['capabilityCalls']==1
    assert crash['adapterCalls']==1 and crash['intentAckBodyCalls']==0
    assert crash['committedStateSHA256']!=crash['stateSHA256'] and crash['committedJournalSHA256']!=crash['journalSHA256']
    assert crash['eventCommand']==crash['serviceCommand'] and crash['eventReceiptApplied'] is True and crash['eventReceiptReplayed'] is False
    assert crash['transactionEvents']==['BEGIN','CANDIDATE_UPDATED','COMMITTED']
    from hashlib import sha256
    command={'plantBindingSHA256':crash['servicePlantBindingSHA256'],'command':crash['serviceCommand']}
    command_sha=sha256(json.dumps(command,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert crash['intent']=={'commandSHA256':command_sha,'state':'PENDING','receiptSHA256':None}
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACTION_PENDING' and inspection['plantEventCount']==1
    assert inspection['intentExists'] is True and inspection['intentState']=='PENDING'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved','intentReserved','intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
        assert inspection[key] is True,'Missing F04 stopped-state evidence: '+key
    for key in ['activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['plantCompletionPreserved'] is True
    completion=inspection['readOnlyReconciliation']
    assert completion['result']=='MATCHING_SIMULATED_COMPLETION_FOUND'
    assert completion['matchedEventSHA256']==completion['journalHeadSHA256']==crash['eventSHA256']
    assert completion['permissionRestored'] is False and completion['commandRetried'] is False
    assert completion['intent']==crash['intent']
    assert completion['commandSHA256']==sha256(json.dumps(crash['serviceCommand'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert inspection['intentReservationsPerformedByInspector']==0
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    assert value['inspectionCppProvenance']['cppCommit']==value['referenceCommits']['cpp']
    assert value['inspectionCppProvenance']['cppWorktreeDirty'] is False
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert [r['windowId'] for r in rows]==['R06-F01','R06-F02','R06-F03','R06-F04']
    for row,step,stage,intent in zip(rows,[1,0,1,1],['PROVISIONED','PROVISIONED','ACTION_PENDING','ACTION_PENDING'],['ABSENT','ABSENT','EMPTY','PENDING']):
        assert row['executionInputCommit']==commit and row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
        assert row['supervisorExitCode']==2 and row['ownerExitCode']==89 and row['plantEventCount']==0
        assert row['serviceStage']==stage and row['intentState']==intent and row['serviceScopeStillBlocked'] is True
        assert row['utilityNextStep']==step and row['utilityReplayRefused'] is (step==1);checks+=1
    finding_rel='docs/handoffs/energy-infrastructure/r06-f05-precommit-finding.json'
    assert finding_rel in tracked
    raw=(ROOT/finding_rel).read_bytes();assert digest(raw)==value['priorAttemptFindingSHA256']
    finding=json.loads(raw)
    assert finding['executionInputCommit']==commit and finding['F05Qualified'] is False
    assert finding['transactionEvents'][-1]=='ROLLED_BACK' and finding['durablePlantEvents']==0
    assert finding['intentState']=='PENDING' and finding['intentAckReceiptExists'] is False
    assert finding['guardChanged'] is False and finding['oldStateReseededOrRetried'] is False;checks+=1
    return checks

def r06_intent_ack_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-intent-ack-evidence.json'
    assert rel in tracked,'F04 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_INTENT_ACK_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F06' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F04 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='INTENT_ACK_COMMITTED_BEFORE_SERVICE_ACK'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and type(crash['sourceActive']) is bool
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==1
    assert crash['serviceStage']=='ACTION_PENDING' and crash['intentExists'] is True and crash['intentState']=='ACKNOWLEDGED'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==crash['capabilityCalls']==1
    assert crash['adapterCalls']==1 and crash['intentAckBodyCalls']==1 and crash['serviceAckBodyCalls']==0
    assert crash['committedStateSHA256']!=crash['stateSHA256'] and crash['committedJournalSHA256']!=crash['journalSHA256']
    assert crash['eventCommand']==crash['serviceCommand'] and crash['eventReceiptApplied'] is True and crash['eventReceiptReplayed'] is False
    assert crash['transactionEvents']==['BEGIN','CANDIDATE_UPDATED','COMMITTED']
    from hashlib import sha256
    command={'plantBindingSHA256':crash['servicePlantBindingSHA256'],'command':crash['serviceCommand']}
    command_sha=sha256(json.dumps(command,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert crash['intent']=={'commandSHA256':command_sha,'state':'ACKNOWLEDGED','receiptSHA256':crash['adapterResponseSHA256']}
    assert crash['storedIntentReceiptSHA256']==crash['adapterResponseSHA256']
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACTION_PENDING' and inspection['plantEventCount']==1
    assert inspection['intentExists'] is True and inspection['intentState']=='ACKNOWLEDGED'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved','intentReserved','intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
        assert inspection[key] is True,'Missing F04 stopped-state evidence: '+key
    for key in ['activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['plantCompletionPreserved'] is True
    completion=inspection['readOnlyReconciliation']
    assert completion['result']=='MATCHING_SIMULATED_COMPLETION_FOUND'
    assert completion['matchedEventSHA256']==completion['journalHeadSHA256']==crash['eventSHA256']
    assert completion['permissionRestored'] is False and completion['commandRetried'] is False
    assert completion['intent']==crash['intent']
    assert completion['commandSHA256']==sha256(json.dumps(crash['serviceCommand'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert inspection['intentAckReceiptPreserved'] is True and inspection['intentAckRewriteRefused'] is True
    assert inspection['intentAcksPerformedByInspector']==inspection['serviceAcksPerformedByInspector']==0
    assert inspection['intentReservationsPerformedByInspector']==0
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    assert value['inspectionCppProvenance']['cppCommit']==value['referenceCommits']['cpp']
    assert value['inspectionCppProvenance']['cppWorktreeDirty'] is False
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert len(rows)==1
    row=rows[0]
    assert row['windowId']=='R06-F05' and row['executionInputCommit']==commit
    assert row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and row['supervisorExitCode']==2 and row['ownerExitCode']==89
    assert row['plantEventCount']==1 and row['serviceStage']=='ACTION_PENDING' and row['intentState']=='PENDING'
    assert row['utilityNextStep']==1 and row['utilityReplayRefused'] is True and row['serviceScopeStillBlocked'] is True;checks+=1
    return checks

def r06_service_ack_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-service-ack-evidence.json'
    assert rel in tracked,'F04 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_SERVICE_ACK_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F07' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F04 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='SERVICE_ACK_COMMITTED_BEFORE_EXPLICIT_SOURCE_REMOVAL'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is True and type(crash['sourceActive']) is bool
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==1
    assert crash['serviceStage']=='ACKNOWLEDGED' and crash['intentExists'] is True and crash['intentState']=='ACKNOWLEDGED'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==1 and crash['capabilityCalls']==2
    assert crash['adapterCalls']==1 and crash['intentAckBodyCalls']==1 and crash['serviceAckBodyCalls']==1 and crash['serviceRetireBodyCalls']==0
    assert crash['committedStateSHA256']!=crash['stateSHA256'] and crash['committedJournalSHA256']!=crash['journalSHA256']
    assert crash['eventCommand']==crash['serviceCommand'] and crash['eventReceiptApplied'] is True and crash['eventReceiptReplayed'] is False
    assert crash['transactionEvents']==['BEGIN','CANDIDATE_UPDATED','COMMITTED']
    from hashlib import sha256
    command={'plantBindingSHA256':crash['servicePlantBindingSHA256'],'command':crash['serviceCommand']}
    command_sha=sha256(json.dumps(command,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert crash['intent']=={'commandSHA256':command_sha,'state':'ACKNOWLEDGED','receiptSHA256':crash['adapterResponseSHA256']}
    assert crash['storedIntentReceiptSHA256']==crash['adapterResponseSHA256']
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACKNOWLEDGED' and inspection['plantEventCount']==1
    assert inspection['intentExists'] is True and inspection['intentState']=='ACKNOWLEDGED'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved','intentReserved','intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
        assert inspection[key] is True,'Missing F04 stopped-state evidence: '+key
    for key in ['activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['plantCompletionPreserved'] is True
    completion=inspection['readOnlyReconciliation']
    assert completion['result']=='MATCHING_SIMULATED_COMPLETION_FOUND'
    assert completion['matchedEventSHA256']==completion['journalHeadSHA256']==crash['eventSHA256']
    assert completion['permissionRestored'] is False and completion['commandRetried'] is False
    assert completion['intent']==crash['intent']
    assert completion['commandSHA256']==sha256(json.dumps(crash['serviceCommand'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert inspection['intentAckReceiptPreserved'] is True and inspection['intentAckRewriteRefused'] is True
    assert inspection['serviceAckPreserved'] is True and inspection['serviceRetirementPerformed'] is False
    assert inspection['intentAcksPerformedByInspector']==inspection['serviceAcksPerformedByInspector']==0
    assert inspection['intentReservationsPerformedByInspector']==0
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    observed=crash['postServiceAckSource'];first=observed['firstSource'];last=observed['inactiveSource']
    assert first['registered'] is True and last['registered'] is True and first['sourceId']==last['sourceId']
    assert type(first['source']['active']) is bool and last['source']['active'] is False
    assert first['source']['ttlMs']==last['source']['ttlMs']==1000
    assert digest(last['sourceId'].encode())==crash['nativeSourceIdSHA256']
    expected_order='OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK' if first['source']['active'] else 'INACTIVE_AT_FIRST_POST_SERVICE_ACK_OBSERVATION'
    assert observed['order']==expected_order and observed['finishedMonotonicNs']>=observed['startedMonotonicNs']
    assert observed['ownerGrantStillActive'] is True and observed['explicitSourceRemovalPerformed'] is False and observed['dedicatedTTLOnlyQualification'] is False
    attempts=observed['attempts'];assert len(attempts)==2
    assert all(r['simulationInvoked'] is False and r['reason']=='SOURCE_OR_LEASE_INVALID' and r['controlAction']=='DENY' for r in attempts)
    assert attempts[0]['simulationCallbacks']==attempts[1]['simulationCallbacks']
    assert crash['serviceAckIntent']==crash['intent'] and crash['serviceAckJournalHeadSHA256']==crash['eventSHA256']
    assert value['nativeDenialScope']=='OWNER_CPP_CORE_ONLY_NOT_FIVE_WORKER_EXPIRY_QUALIFICATION';checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    assert value['inspectionCppProvenance']['cppCommit']==value['referenceCommits']['cpp']
    assert value['inspectionCppProvenance']['cppWorktreeDirty'] is False
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert len(rows)==1
    row=rows[0]
    assert row['windowId']=='R06-F06' and row['executionInputCommit']==commit
    assert row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and row['supervisorExitCode']==2 and row['ownerExitCode']==89
    assert row['plantEventCount']==1 and row['serviceStage']=='ACTION_PENDING' and row['intentState']=='ACKNOWLEDGED'
    assert row['utilityNextStep']==1 and row['utilityReplayRefused'] is True and row['serviceScopeStillBlocked'] is True;checks+=1
    return checks

def r06_source_removed_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-source-removed-evidence.json'
    assert rel in tracked,'F04 evidence must be tracked'
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_SOURCE_REMOVED_SOURCE_PINNED_STOP_INSPECT_EVIDENCE'
    assert value['windowId']=='R06-F08' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    for key in ['quorumQualificationPerformed','currentEngineMainQualified','allWindowsQualified','automaticRecoveryQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'F04 prefix evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0 and value['supervisorExitCode']==2;checks+=1
    crash=value['crash'];inspection=value['inspection']
    assert crash['phase']=='SOURCE_REMOVED_BEFORE_DURABLE_RETIRED'
    assert crash['exitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
    assert crash['sourceRegistered'] is False and crash['sourceActive'] is None
    assert crash['utilityNextStep']==1 and crash['plantEventCount']==1
    assert crash['serviceStage']=='ACKNOWLEDGED' and crash['intentExists'] is True and crash['intentState']=='ACKNOWLEDGED'
    assert crash['intentReserveCalls']==crash['commandGateConstructions']==1 and crash['capabilityCalls']==2
    assert crash['adapterCalls']==1 and crash['intentAckBodyCalls']==1 and crash['serviceAckBodyCalls']==1 and crash['serviceRetireBodyCalls']==1 and crash['retiredTransitionBodyCalls']==0
    assert crash['committedStateSHA256']!=crash['stateSHA256'] and crash['committedJournalSHA256']!=crash['journalSHA256']
    assert crash['eventCommand']==crash['serviceCommand'] and crash['eventReceiptApplied'] is True and crash['eventReceiptReplayed'] is False
    assert crash['transactionEvents']==['BEGIN','CANDIDATE_UPDATED','COMMITTED']
    from hashlib import sha256
    command={'plantBindingSHA256':crash['servicePlantBindingSHA256'],'command':crash['serviceCommand']}
    command_sha=sha256(json.dumps(command,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert crash['intent']=={'commandSHA256':command_sha,'state':'ACKNOWLEDGED','receiptSHA256':crash['adapterResponseSHA256']}
    assert crash['storedIntentReceiptSHA256']==crash['adapterResponseSHA256']
    assert crash['serviceCommand']['storagePowerKw']==crash['utilityStoragePowerKw']=='-4'
    assert crash['serviceCommand']['id']==crash['utilityCommandId']
    assert crash['serviceCommand']['expectedStateSHA256']==crash['utilityStateSHA256']==crash['stateSHA256']
    assert crash['utilityJournalSHA256']==crash['journalSHA256']
    assert crash['serviceUtilityRequestSHA256']==crash['utilityRequestSHA256']
    assert crash['servicePlantBindingSHA256']==crash['utilityPlantBindingSHA256']
    assert crash['serviceSourceIdSHA256']==crash['nativeSourceIdSHA256']
    assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
    assert crash['processGroupId']==crash['ownerPid'] and inspection['deadOwnerPid']==crash['ownerPid'];checks+=1
    assert inspection['serviceStage']=='ACKNOWLEDGED' and inspection['plantEventCount']==1
    assert inspection['intentExists'] is True and inspection['intentState']=='ACKNOWLEDGED'
    assert inspection['utilityState']['nextStep']==1
    for key in ['utilityConsumedPreserved','serviceScopeStillBlocked','oldWriterRegrantRefused','utilityReplayRefused','negativeTestSourceRemoved','intentReserved','intentReservationPreserved','intentReplayReservationRefused','intentReplacementRefused']:
        assert inspection[key] is True,'Missing F04 stopped-state evidence: '+key
    for key in ['activeSourceTTLExpiryQualified','automaticServiceRetirementPerformed','commandCapabilityMinted','commandDispatched','nativeLeaseRestored','domainAdmission']:
        assert inspection[key] is False,'Inspection cannot promote '+key
    assert inspection['plantCompletionPreserved'] is True
    completion=inspection['readOnlyReconciliation']
    assert completion['result']=='MATCHING_SIMULATED_COMPLETION_FOUND'
    assert completion['matchedEventSHA256']==completion['journalHeadSHA256']==crash['eventSHA256']
    assert completion['permissionRestored'] is False and completion['commandRetried'] is False
    assert completion['intent']==crash['intent']
    assert completion['commandSHA256']==sha256(json.dumps(crash['serviceCommand'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert inspection['intentAckReceiptPreserved'] is True and inspection['intentAckRewriteRefused'] is True
    assert inspection['serviceAckPreserved'] is True and inspection['serviceRetirementPerformed'] is False
    assert inspection['intentAcksPerformedByInspector']==inspection['serviceAcksPerformedByInspector']==0
    assert inspection['intentReservationsPerformedByInspector']==0
    assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0;checks+=1
    observed=crash['postServiceAckSource'];first=observed['firstSource'];last=observed['inactiveSource']
    assert first['registered'] is True and last['registered'] is True and first['sourceId']==last['sourceId']
    assert type(first['source']['active']) is bool and last['source']['active'] is False
    assert first['source']['ttlMs']==last['source']['ttlMs']==1000
    assert digest(last['sourceId'].encode())==crash['nativeSourceIdSHA256']
    expected_order='OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK' if first['source']['active'] else 'INACTIVE_AT_FIRST_POST_SERVICE_ACK_OBSERVATION'
    assert observed['order']==expected_order and observed['finishedMonotonicNs']>=observed['startedMonotonicNs']
    assert observed['ownerGrantStillActive'] is True and observed['explicitSourceRemovalPerformed'] is False and observed['dedicatedTTLOnlyQualification'] is False
    attempts=observed['attempts'];assert len(attempts)==2
    assert all(r['simulationInvoked'] is False and r['reason']=='SOURCE_OR_LEASE_INVALID' and r['controlAction']=='DENY' for r in attempts)
    assert attempts[0]['simulationCallbacks']==attempts[1]['simulationCallbacks']
    assert crash['serviceAckIntent']==crash['intent'] and crash['serviceAckJournalHeadSHA256']==crash['eventSHA256']
    assert value['nativeDenialScope']=='OWNER_CPP_CORE_ONLY_NOT_FIVE_WORKER_EXPIRY_QUALIFICATION';checks+=1
    removal=crash['removalEvent'];removed=crash['removedSource'];attempts=crash['afterRemovalAttempts']
    assert removal['event']=='ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED'
    assert removal['retired']==removed and removed['registered'] is False and removed['source'] is None
    assert removal['expired']['registered'] is True and removal['expired']['source']['active'] is False
    assert removal['expired']['sourceId']==removed['sourceId']==last['sourceId']
    assert digest(removed['sourceId'].encode())==crash['nativeSourceIdSHA256']
    assert removal['expiredNativeAttempt']['simulationInvoked'] is False
    assert len(attempts)==2 and all(r['simulationInvoked'] is False and r['controlAction']=='DENY' for r in attempts)
    assert attempts[0]['simulationCallbacks']==attempts[1]['simulationCallbacks']==removal['expiredNativeAttempt']['simulationCallbacks']
    assert inspection['originalSourceRemovalCheckpointVerified'] is True
    assert inspection['originalSourceRemovalScope']==value['nativeRemovalScope']=='OWNER_CPP_CORE_BEFORE_OWNER_DEATH'
    assert inspection['retiredTransitionPerformedByInspector'] is False;checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    assert value['inspectionCppProvenance']['cppCommit']==value['referenceCommits']['cpp']
    assert value['inspectionCppProvenance']['cppWorktreeDirty'] is False
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert len(value['orderAudit']['windows'])==10 and value['nominalRunnerStop']['errorType']=='ExpectedWindowStop';checks+=1
    rows=value['sharedCodeRegressions'];assert len(rows)==1
    row=rows[0]
    assert row['windowId']=='R06-F07' and row['executionInputCommit']==commit
    assert row['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and row['supervisorExitCode']==2 and row['ownerExitCode']==89
    assert row['plantEventCount']==1 and row['serviceStage']=='ACKNOWLEDGED' and row['intentState']=='ACKNOWLEDGED'
    assert row['utilityNextStep']==1 and row['utilityReplayRefused'] is True and row['serviceScopeStillBlocked'] is True;checks+=1
    finding_rel='docs/handoffs/energy-infrastructure/r06-source-removal-metadata-finding.json'
    assert finding_rel in tracked
    raw=(ROOT/finding_rel).read_bytes();assert digest(raw)==value['metadataFindingSHA256']
    finding=json.loads(raw)
    assert finding['kind']=='R06_F08_FROZEN_REPLY_REGISTRATION_METADATA_FINDING'
    assert finding['rawCheckpointSHA256']==value['rawSHA256']['work/r06-checkpoint.json']
    assert finding['executionInputCommit']==commit and finding['nativeHelperSHA256']==value['inspectionCppProvenance']['ownedPins']['tools/native_observation_core.cpp']
    assert finding['actualSourceStateRegistered'] is False and finding['actualSourceStateIsNull'] is True
    assert finding['denialReplyRegistrationFlags']==[r['nativePeCoreSourceRegistered'] for r in crash['afterRemovalAttempts']]==[True,True]
    assert finding['metadataFixApplied'] is False and finding['guardsWeakened'] is False;checks+=1
    return checks


def r06_authority_fault_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-authority-faults-evidence.json'
    assert rel in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_F09_SOURCE_PINNED_AUTHORITY_FAULT_EVIDENCE'
    assert value['windowId']=='R06-F09' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and value['supervisorExitCode']==2
    for key in ['allWindowsQualified','automaticRecoveryQualified','currentEngineMainQualified','reviewerDecisionRecorded','domainAdmission']:
        assert value[key] is False,'Authority fault evidence cannot promote '+key
    assert value['fullAcceptanceCasesRun']==0;checks+=1
    expected={
      'expire-before-begin':('EXPIRY','BEFORE_SERVICE_BEGIN','PROVISIONED','EMPTY',[]),
      'revoke-before-begin':('REVOCATION','BEFORE_SERVICE_BEGIN','PROVISIONED','EMPTY',[]),
      'expire-before-commit':('EXPIRY','SECOND_PROTECTED_AUTHORIZATION_AFTER_CANDIDATE_UPDATE','ACTION_PENDING','PENDING',['BEGIN','CANDIDATE_UPDATED','ROLLED_BACK']),
      'revoke-before-commit-fence':('REVOCATION','BEFORE_AUTHORITY_EXECUTION_FENCE','ACTION_PENDING','PENDING',[])}
    assert [r['case'] for r in value['cases']]==list(expected)
    build=value['cases'][0]['workerBuild'];assert build['reused'] is False
    for row in value['cases']:
        kind,boundary,stage,intent,audit=expected[row['case']];crash=row['crash'];inspection=row['inspection'];fault=crash['fault']
        assert crash['ownerExitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
        assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3 and inspection['deadOwnerPid']==crash['ownerPid']
        assert crash['plantEventCount']==inspection['plantEventCount']==0 and crash['stateSHA256']==crash['expectedStateSHA256'] and crash['journalSHA256']==crash['expectedJournalSHA256']
        assert crash['serviceStage']==inspection['serviceStage']==stage and crash['intentState']==inspection['intentState']==intent
        assert fault['kind']==kind and fault['boundary']==boundary and fault['firstSource']['registered'] is True and fault['firstSource']['source']['active'] is True
        assert fault['sourceAfterFault']['registered'] is True and fault['firstSource']['sourceId']==fault['sourceAfterFault']['sourceId']
        attempts=fault['attempts'];assert len(attempts)==2 and all(r['simulationInvoked'] is False and r['controlAction']=='DENY' for r in attempts)
        assert attempts[0]['simulationCallbacks']==attempts[1]['simulationCallbacks']
        assert fault['ownerGrantWallLifetimeStillValid'] is True and fault['nativeScope']=='OWNER_CPP_CORE_ONLY' and fault['isolatedTTLOrNativeLeaseCausationQualified'] is False
        assert fault['ownerGrantActiveAfterFault'] is (kind=='EXPIRY')
        assert attempts[0]['reason']==('SOURCE_OR_LEASE_INVALID' if kind=='EXPIRY' else 'OWNER_INVALID_AT_USE')
        if kind=='EXPIRY':assert fault['sourceAfterFault']['source']['active'] is False
        assert [r['event'] for r in crash['transactionAudit']]==audit
        assert crash['utility']['nextStep']==1 and crash['utility']['lastReceipt']['statement']['stateSHA256']==crash['stateSHA256'] and crash['utility']['lastReceipt']['statement']['journalSHA256']==crash['journalSHA256']
        if intent=='EMPTY':assert crash['intent'] is None and crash['intentCommand'] is None and crash['adapterCalls']==0 and crash['gatewayReuseRefused'] is False
        else:
            assert crash['intent']['state']=='PENDING' and crash['intent']['receiptSHA256'] is None and crash['adapterCalls']==1 and crash['gatewayReuseRefused'] is True
            command=crash['intentCommand'];assert digest(json.dumps(command,sort_keys=True,separators=(',',':')).encode())==crash['intent']['commandSHA256']
            assert command['command']==crash['serviceCommand'] and crash['serviceUtilityRequestSHA256']==crash['utility']['lastReceipt']['requestSHA256']
        if row['case']=='expire-before-commit':assert fault['commandDeadlineExpired'] is True
        if audit:assert crash['transactionAudit'][0]['beforeJournalSHA256']==crash['journalSHA256'] and crash['transactionAudit'][1]['transactionReadbackMatched'] is True
        for key in ['serviceScopeStillBlocked','utilityConsumedPreserved','utilityReplayRefused','oldWriterRegrantRefused','negativeTestSourceRemoved']:assert inspection[key] is True
        for key in ['commandDispatched','capabilityRestored','intentOrServiceAckWritten','serviceRetired','domainAdmission']:assert inspection[key] is False
        for key in ['reservationProbesPerformed','reservationRewriteRefused']:assert inspection[key] is (intent=='PENDING')
        assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0
        assert row['workerBuild']['fileInventorySHA256']==build['fileInventorySHA256'] and row['workerBuild']['originProvenanceSHA256']==build['originProvenanceSHA256']
        checks+=1
    adjacent=value['adjacentF08'];assert adjacent['windowId']=='R06-F08' and adjacent['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION'
    assert adjacent['plantEventCount']==1 and adjacent['sourceRegistered'] is False and adjacent['sourceIsNull'] is True and adjacent['serviceStage']=='ACKNOWLEDGED'
    assert adjacent['retiredTransitionBodyCalls']==0 and adjacent['serviceScopeStillBlocked'] is True and adjacent['workerBuild']['reused'] is True
    assert adjacent['workerBuild']['fileInventorySHA256']==build['fileInventorySHA256'];checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert value['oneVerifiedWorkerBuildReused'] is True
    assert value['dependencyVerification']['unchanged'] is True and value['dependencyVerification']['installationPerformed'] is False
    assert digest(subprocess.check_output(['git','show',commit+':package-lock.json'],cwd=ROOT))==value['packageLockSHA256']
    rel='docs/handoffs/energy-infrastructure/r06-f09-preparation-finding.json';assert rel in tracked
    raw=(ROOT/rel).read_bytes();assert digest(raw)==value['preparationFindingSHA256']
    finding=json.loads(raw);assert finding['faultOwnersStarted']==finding['faultCheckpointsProduced']==0
    assert finding['installationPerformed'] is False and finding['authorityChecksChanged'] is False;checks+=1
    rel='docs/handoffs/energy-infrastructure/r06-f09-inspection-finding.json';assert rel in tracked
    raw=(ROOT/rel).read_bytes();assert digest(raw)==value['inspectionFindingSHA256']
    finding=json.loads(raw);assert finding['freshInspectionPassed'] is False and finding['durablePlantEvents']==0
    assert finding['authorityChecksWeakened'] is False and finding['oldStateReseededOrRetried'] is False;checks+=1
    rel='docs/handoffs/energy-infrastructure/r06-f09-expiry-boundary-finding.json';assert rel in tracked
    raw=(ROOT/rel).read_bytes();assert digest(raw)==value['expiryFindingSHA256']
    finding=json.loads(raw);assert finding['acceptedAsQualification'] is False and finding['durablePlantEvents']==0
    assert finding['transactionEvents'][-1]=='ROLLED_BACK' and finding['authorityOrAgreementGuardWeakened'] is False;checks+=1
    return checks


def r06_restart_scope_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-restart-scope-evidence.json';assert rel in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_F10_SOURCE_PINNED_FRESH_ENROLLMENT_SCOPE_EVIDENCE'
    assert value['windowId']=='R06-F10' and value['result']=='PASS_STOP_INSPECT_PENDING_RECONCILIATION' and value['supervisorExitCode']==2
    for key in ['allWindowsQualified','automaticRecoveryQualified','currentEngineMainQualified','reviewerDecisionRecorded','domainAdmission']:assert value[key] is False
    assert value['fullAcceptanceCasesRun']==0;checks+=1
    rows=value['origins'];assert [r['origin'] for r in rows]==['pending-source-present','ack-source-removed']
    first_build=rows[0]['workerBuild'];assert first_build['reused'] is False and rows[1]['workerBuild']['reused'] is True
    for row,events,stage,intent,registered in zip(rows,[0,1],['ACTION_PENDING','ACKNOWLEDGED'],['PENDING','ACKNOWLEDGED'],[True,False]):
        crash=row['crash'];inspection=row['inspection'];proof=inspection['restartIdentityProof']
        assert crash['ownerExitCode']==89 and crash['workerCount']==4 and crash['workersTerminatedOnOwnerLoss'] is True
        assert len({crash['ownerPid'],crash['supervisorPid'],inspection['pid']})==3
        assert proof['pid']==inspection['pid'] and proof['deadOwnerPid']==inspection['deadOwnerPid']==crash['ownerPid']
        assert proof['kind']=='R06_FRESH_EXPLICIT_ENROLLMENT_SCOPE_PROOF' and proof['origin']==row['origin']
        assert crash['plantEventCount']==inspection['plantEventCount']==events and crash['serviceStage']==inspection['serviceStage']==stage
        assert crash['intentState']==inspection['intentState']==intent and crash['sourceRegistered']==registered
        for old,new in [('oldEnrollmentSHA256','freshEnrollmentSHA256'),('oldWriterRevision','freshWriterRevision'),('oldEpochSHA256','freshEpochSHA256'),('oldSourceIdSHA256','freshSourceIdSHA256')]:
            assert len(proof[old])==len(proof[new])==64 and proof[old]!=proof[new]
            assert proof[old]==crash[old]
        assert proof['oldSourceRegisteredAtCheckpoint'] is registered and proof['nativeScope']=='FRESH_OWNER_CPP_CORE_ONLY'
        for key in ['sameCertificatePin','freshSourceRegistered','explicitFreshEnrollmentActive','samePinnedSourceCode','oldIntentScopeBindingRefused']:assert proof[key] is True
        for key in ['freshSourceActive','freshCommandCapabilityMinted','oldCapabilityRestored','oldCommandDispatched','oldLeaseRestored','operationalAuthorizationIssued']:assert proof[key] is False
        assert proof['nativeAfterScopeProbe']['simulationInvoked'] is False and proof['nativeAfterScopeProbe']['simulationCallbacks']==0
        assert inspection['nativeColdAttempt']['simulationInvoked'] is False and inspection['nativeColdAttempt']['simulationCallbacks']==0
        for key in ['serviceScopeStillBlocked','oldWriterRegrantRefused','negativeTestSourceRemoved','freshNegativeTestEnrollmentIssuedAndRevoked']:assert inspection[key] is True
        for key in ['nativeLeaseRestored','commandCapabilityMinted','commandDispatched','automaticServiceRetirementPerformed','domainAdmission']:assert inspection[key] is False
        assert row['workerBuild']['fileInventorySHA256']==first_build['fileInventorySHA256'] and row['workerBuild']['originProvenanceSHA256']==first_build['originProvenanceSHA256']
        checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    assert digest(blob('asset-manifest.json'))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['orderAudit']['sourceSHA256'],value['inspectionCppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(blob(name))==sha;checks+=1
    assert value['dependencyVerification']['unchanged'] is True and value['dependencyVerification']['installationPerformed'] is False
    assert digest(subprocess.check_output(['git','show',commit+':package-lock.json'],cwd=ROOT))==value['packageLockSHA256'];checks+=1
    return checks

def r06_reconciliation_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-reconciliation-assessment-evidence.json';assert rel in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_READ_ONLY_RECONCILIATION_ASSESSMENT_EVIDENCE'
    for key in ['freshNativeRun','accountableDispositionRecorded','automaticRecoveryQualified','domainAdmission']:assert value[key] is False
    assert value['fullAcceptanceCasesRun']==0 and value['assessmentTestsPassed']==12;checks+=1
    commit=value['assessmentInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    for name,sha in value['sourceSHA256'].items():
        assert name in ['tools/operating_reconciliation.py','tools/test_operating_reconciliation.py','documents/workflow/r06-accountable-reconciliation.md','asset-manifest.json']
        assert digest(subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT))==sha;checks+=1
    previous=json.loads((HANDOFF/'r06-restart-scope-evidence.json').read_text())
    assert value['simulatorInputCommit']==previous['executionInputCommit'];checks+=1
    assert [r['origin'] for r in value['rows']]==['pending-source-present','ack-source-removed']
    for row,old,classification in zip(value['rows'],previous['origins'],['PENDING_NO_MATCHING_COMPLETION','ACK_MATCHING_COMPLETION_SERVICE_ACKNOWLEDGED']):
        report=row['assessment'];assert row['databaseBytesUnchanged'] is True and report['classification']==classification
        assert report['scope']==old['crash']['oldWriterRevision'] and report['serviceStage']==old['crash']['serviceStage'] and report['intentState']==old['crash']['intentState']
        assert report['kind']=='TEST_ONLY_INTERRUPTED_SERVICE_ASSESSMENT' and report['controlAction']=='DENY' and report['serviceScopeStillBlocked'] is True
        for key in ['commandRetried','ackWritten','serviceRetired','permissionRestored','operationalAuthorizationIssued','domainAdmission']:assert report[key] is False
        assert report['sourceRemovalStatus']==report['authorityStatus']=='NOT_ASSESSED' and report['accountableReviewStatus']=='PENDING' and report['fullAcceptanceCasesRun']==0
        assert len(report['capturedEvidenceSHA256'])==64
        assert report['commandSHA256']==old['crash']['intent']['commandSHA256']
        if report['intentState']=='ACKNOWLEDGED':
            prior=old['inspection']['readOnlyReconciliation'];assert report['matchedEventSHA256']==prior['matchedEventSHA256'] and report['journalHeadSHA256']==prior['journalHeadSHA256']
        else:assert report['matchedEventSHA256'] is None
        checks+=1
    assert value['installationPerformed'] is True and value['installationScope']=='APPROVED_TASK_OWNED_LOCK_PINNED_SCRIPTS_DISABLED'
    deps=value['localDependencies'];assert len(deps)==6 and all(d['actualVersion']==d['lockVersion'] for d in deps);checks+=1
    return checks

def r06_preintent_utility_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-preintent-utility-evidence.json';assert rel in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_PREINTENT_SIGNED_UTILITY_ASSESSMENT_EVIDENCE'
    for key in ['freshNativeRun','accountableDispositionRecorded','automaticRecoveryQualified','domainAdmission','installationPerformed']:assert value[key] is False
    assert value['fullAcceptanceCasesRun']==0 and value['assessmentTestsPassed']==15;checks+=1
    commit=value['assessmentInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    for name,sha in value['sourceSHA256'].items():
        assert name in ['tools/preintent_reconciliation.py','tools/test_preintent_reconciliation.py','tools/operating_reconciliation.py','documents/workflow/r06-preintent-utility-assessment.md','asset-manifest.json']
        assert digest(subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT))==sha;checks+=1
    assert [r['windowId'] for r in value['rows']]==['R06-F01','R06-F02']
    for row,name,step in zip(value['rows'],['r06-first-window-evidence.json','r06-pre-intake-evidence.json'],[1,0]):
        prior=json.loads((HANDOFF/name).read_text());report=row['assessment']
        assert row['simulatorInputCommit']==prior['executionInputCommit'] and row['originalCheckpointSHA256']==prior['rawSHA256']['work/r06-checkpoint.json']
        assert row['freshNativeRun'] is False and row['databaseBytesUnchanged'] is True
        expected='PREINTENT_UTILITY_CONSUMED_REQUIRES_REVIEW' if step else 'PREINTENT_UTILITY_UNCONSUMED_REQUIRES_REVIEW'
        assert report['kind']=='TEST_ONLY_PREINTENT_UTILITY_ASSESSMENT' and report['classification']==expected and report['serviceStage']=='PROVISIONED'
        assert report['intentStorageStatus']=='ABSENT_AT_BOTH_OBSERVATIONS_NOT_HISTORICAL_PROOF' and report['utilityNextStep']==prior['crash']['utilityNextStep']==step
        assert report['journalSHA256']==prior['crash']['journalSHA256'] and len(report['scope'])==len(report['capturedEvidenceSHA256'])==64
        assert report['signatureStatus']=='PINNED_TEST_SIGNER_RECHECKED_NOT_CURRENT_AUTHORITY' and report['currentUtilityFreshness']=='NOT_ASSESSED'
        assert report['sourceRemovalStatus']==report['authorityStatus']=='NOT_ASSESSED' and report['accountableReviewStatus']=='PENDING'
        assert report['serviceScopeStillBlocked'] is True and report['controlAction']=='DENY' and report['fullAcceptanceCasesRun']==0
        for key in ['utilityConsumedByAssessor','commandRetried','ackWritten','serviceRetired','permissionRestored','operationalAuthorizationIssued','domainAdmission']:assert report[key] is False
        if step:assert report['utilityRequestSHA256']==prior['crash']['utilityRequestSHA256'] and len(report['utilityReceiptSHA256'])==64
        else:assert report['utilityReceiptSHA256'] is None
        checks+=1
    previous=json.loads((HANDOFF/'r06-reconciliation-assessment-evidence.json').read_text())
    assert value['existingApprovedLockDependenciesUnchanged'] is True and value['dependencyInventorySHA256']==previous['dependencyInventorySHA256']
    assert value['packageLockSHA256']==previous['packageLockSHA256']==digest(subprocess.check_output(['git','show',commit+':package-lock.json'],cwd=ROOT));checks+=1
    return checks

def r06_removal_witness_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-revocation-removal-evidence.json';finding='docs/handoffs/energy-infrastructure/r06-removal-startup-finding.json'
    assert rel in tracked and finding in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_LIVE_CPP_REVOCATION_REMOVAL_WITNESS_QUALIFICATION_NOT_ACCEPTANCE' and value['result']=='PASS_BOUNDED_WITNESS_NOT_ACCEPTANCE'
    assert value['supervisorExitCode']==2 and value['nativeLibraryBuiltFresh'] is True and value['fullAcceptanceCasesRun']==0 and value['unitTestsPassed']==12
    for key in ['sourceRemovalPerformedByAssessor','authorityModifiedByAssessor','externalSourcesQualified','currentEngineMainQualified','dispositionAuthorized','serviceRetirementPerformed','automaticRecoveryQualified','domainAdmission','installationPerformed']:assert value[key] is False
    assert value['cppProvenance']['cppWorktreeDirty'] is False;checks+=1
    negatives=value['negativeCases'];assert set(negatives)=={'registeredSourceRefused','reusedWitnessRefused','activeAuthorityRefused','replacementCoreRefused','closedOriginalCoreRefused'} and all(x is True for x in negatives.values());checks+=1
    assert [p['case'] for p in value['proofs']]==['registered-then-explicit-removal','removed-then-explicit-revocation']
    assert len({p['witness']['scope'] for p in value['proofs']})==2
    for row in value['proofs']:
        proof=row['witness'];authority=proof['authority'];denial=row['nativeAfterCapture']
        assert row['authorityBytesUnchangedByCapture'] is True and row['removalPerformedByHarness'] is True and row['revocationPerformedByHarness'] is True
        assert proof['kind']=='TEST_ONLY_SAME_OWNER_CPP_REMOVAL_WITNESS' and proof['pid']==value['pid'] and proof['controlAction']=='DENY'
        assert proof['nativeCoverage']=='ORIGINAL_OWNER_CPP_CORE_ONLY' and proof['externalSourceCoverage']=='NOT_ASSESSED' and proof['nativeReads']==2 and proof['fullAcceptanceCasesRun']==0
        assert proof['finishedMonotonicNs']>=proof['startedMonotonicNs']
        for key in ['sameLiveOwnerCore','nativeSourceValueIsNull','authoritySnapshotHeldDuringNativeReads']:assert proof[key] is True
        for key in ['nativeSourceRegistered','allSourcesRemoved','dispositionAuthorized','sourceRemovedByAssessor','authorityModified','commandRetried','serviceRetired','permissionRestored','domainAdmission']:assert proof[key] is False
        assert authority['kind']=='TEST_ONLY_READ_ONLY_REVOCATION_SNAPSHOT' and authority['scope']==proof['scope'] and authority['terminalRevocationPresent'] is True and authority['revocationStatus']=='ENROLLMENT_REVOKED'
        assert authority['clockStatus']=='LOCAL_UNQUALIFIED' and authority['authorityModified'] is False and authority['permissionRestored'] is False and authority['controlAction']=='DENY'
        for key in ['scope','sourceIdSHA256','anchorSHA256','nativeReadbackSHA256']:assert len(proof[key])==64
        for key in ['authoritySHA256','enrollmentSHA256','enrollmentScopeSHA256','authorityEvidenceSHA256']:assert len(authority[key])==64
        assert denial['simulationInvoked'] is False and denial['simulationCallbacks']==0 and denial['controlAction']=='DENY';checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    assert digest(subprocess.check_output(['git','show',commit+':'+prefix+'asset-manifest.json'],cwd=ROOT))==value['executionAssetManifestSHA256'];checks+=1
    for group in [value['qualifierSourceSHA256'],value['helperSourceSHA256'],value['cppProvenance']['ownedPins']]:
        for name,sha in group.items():
            assert name.startswith(('tools/','candidate-machines/')) and '..' not in name
            assert digest(subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT))==sha;checks+=1
    old=json.loads((HANDOFF/'r06-reconciliation-assessment-evidence.json').read_text())
    assert value['existingApprovedLockDependenciesUnchanged'] is True and value['dependencyInventorySHA256']==old['dependencyInventorySHA256']
    assert value['packageLockSHA256']==old['packageLockSHA256']==digest(subprocess.check_output(['git','show',commit+':package-lock.json'],cwd=ROOT));checks+=1
    failed=json.loads((ROOT/finding).read_text());assert failed['executionInputCommit']==commit and failed['result']=='REJECTED_BEFORE_NATIVE_BUILD' and failed['exitCode']==1
    assert failed['underlyingCauseConfirmed'] is False and failed['nativeWitnessQualified'] is False and failed['domainAdmission'] is False;checks+=1
    return checks

def r06_cleanup_inventory_packet(tracked):
    rel='docs/handoffs/energy-infrastructure/r06-cleanup-inventory-evidence.json';assert rel in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_REQUIRED_CLEANUP_INVENTORY_ASSERTION_PROFILE_EVIDENCE' and value['syntheticOnly'] is True
    for key in ['originalOwnerInventoryCaptured','freshNativeRun','liveExternalConnectorQualified','inventoryComplete','allSourcesRemoved','dispositionAuthorized','domainAdmission','installationPerformed']:assert value[key] is False
    assert value['fullAcceptanceCasesRun']==0 and value['approvedProductionConnectorCount']==0 and value['testsPassed']=={'inventory':17,'sameOwnerWitness':12,'writerAuthority':14,'specialistCertification':7,'recovery':63,'R06Review':3};checks+=1
    commit=value['executionInputCommit'];subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    prefix='machine_factory/domains/energyInfrastructure/'
    def blob(name):return subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
    for name,sha in value['sourceSHA256'].items():
        assert name.startswith(('tools/','assets/','acceptance/','documents/')) or name=='asset-manifest.json'
        assert '..' not in name and digest(blob(name))==sha;checks+=1
    inventory=value['fixtureInventory'];rows=inventory['resources'];members=['cpp','lsp','scala','rust','go']
    assert [r['member'] for r in rows]==members and len({r['runtimeInstanceSHA256'] for r in rows})==5
    assert inventory['kind']=='TEST_ONLY_REQUIRED_SOURCE_CLEANUP_INVENTORY' and inventory['externalDiscovery']=='PENDING_ACCOUNTABLE_SCOPE_INVENTORY'
    assert inventory['inventoryComplete'] is False and inventory['sharedProviderShutdownAuthorized'] is False and inventory['domainAdmission'] is False
    assert inventory['profileSHA256']==value['sourceSHA256']['assets/r06-cleanup-inventory-profile.json']
    assert digest(json.dumps(inventory,sort_keys=True,separators=(',',':'),allow_nan=False).encode())==value['fixtureInventorySHA256'];checks+=1
    profile=json.loads(blob('assets/r06-cleanup-inventory-profile.json'));operating=json.loads(blob('assets/ac01-operating-service.json'))
    for row,entry in zip(rows,profile['requiredNativeMembers']):
        assert row['member']==entry['member'] and row['sourceFile']==entry['sourceFile'] and row['sourceFileSHA256']==digest(blob(entry['sourceFile']))
        expected=operating['nativeSourcePrefix']+inventory['scope'][:12] if row['member']=='cpp' else 'energy.source'
        assert row['sourceId']==expected;checks+=1
    policy=json.loads(blob('acceptance/r06-cleanup-connector-policy.json'));assert policy['connectors']=={} and policy['status']=='NO_CONNECTOR_BINDINGS_APPROVED';checks+=1
    for name,complete in [('shippedEmptyPolicyAssessment',False),('syntheticSignedAssessment',True)]:
        report=value[name];assert report['kind']=='TEST_ONLY_CLEANUP_INVENTORY_ASSESSMENT' and report['inventorySHA256']==value['fixtureInventorySHA256']
        assert report['requiredNativeAssertionsPresent'] is complete and report['missingRequiredMembers']==([] if complete else members)
        assert [r['member'] for r in report['verifiedReceipts']]==(members if complete else [])
        assert all(r['assertionStatus']=='SIGNATURE_VERIFIED_NOT_CONNECTOR_QUALIFICATION' for r in report['verifiedReceipts'])
        assert report['connectorLiveQualification']=='NOT_ESTABLISHED_BY_SIGNATURE' and report['externalDiscovery']=='PENDING_ACCOUNTABLE_SCOPE_INVENTORY'
        assert report['serviceScopeStillBlocked'] is True and report['controlAction']=='DENY' and report['fullAcceptanceCasesRun']==0
        for key in ['inventoryComplete','allSourcesRemoved','dispositionAuthorized','sourceRemovedByAssessor','sharedProviderShutdownAuthorized','permissionRestored','domainAdmission']:assert report[key] is False
        checks+=1
    return checks

def r06_nominal_reconciliation_packet(tracked):
    import base64,shutil,tempfile
    rel='docs/handoffs/energy-infrastructure/r06-nominal-reconciliation-evidence.json';finding='docs/handoffs/energy-infrastructure/r06-nominal-api-development-findings.json'
    assert rel in tracked and finding in tracked
    value=json.loads((ROOT/rel).read_text());checks=0
    assert value['kind']=='R06_C04_PINNED_NOMINAL_RECONCILIATION_API_QUALIFICATION' and value['result']=='PASS_ALL_TEN_WINDOWS_WITH_EXPLICIT_DISPOSITION'
    assert value['mappedWindows']==10 and value['nativeOrigins']==14 and value['apiTestsPassed']==18
    assert value['scope']=='PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION' and value['C05AndReleaseGatesAreSeparate'] is True
    assert value['fixtureApprovalKeysOnly'] is True and value['unitAndNativeRuntimeBytesMatch'] is True
    for key in ['ownerReviewDecisionRecorded','independentReviewCompleted','automaticRecoveryQualified','domainAdmission']:assert value[key] is False
    assert value['fullAcceptanceCasesRun']==0
    assert value['apiCrashPoints']==['after_decision','after_evidence','after_audit_insert','after_service_update','before_commit','after_commit'];checks+=1
    prefix='machine_factory/domains/energyInfrastructure/';native=value['nativeExecutionInputCommit'];unit=value['unitExecutionInputCommit']
    for commit in [native,unit]:subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    for name,sha in value['runtimeImplementationSHA256'].items():
        assert name.startswith(('tools/','assets/')) and '..' not in name
        for commit in [native,unit]:assert digest(subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT))==sha
        checks+=1
    assert digest(subprocess.check_output(['git','show',native+':'+prefix+'asset-manifest.json'],cwd=ROOT))==value['nativeExecutionAssetManifestSHA256']
    assert digest(subprocess.check_output(['git','show',unit+':'+prefix+'tools/test_nominal_reconciliation.py'],cwd=ROOT))==value['unitTestSHA256'];checks+=1
    expected=['F01','F02','F03','F04','F05','F06','F07','F08','F09-expire-before-begin','F09-revoke-before-begin','F09-expire-before-commit','F09-revoke-before-commit-fence','F10-pending-source-present','F10-ack-source-removed']
    rows=value['rows'];assert [r['origin'] for r in rows]==expected and len({r['receipt']['scope'] for r in rows})==14
    jsha=lambda x:digest(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
    openssl=shutil.which('openssl');assert openssl,'OpenSSL required to verify fixture approval signatures'
    with tempfile.TemporaryDirectory(prefix='ei-c04-portable-') as directory:
        temp=Path(directory);key=temp/'fixture-public.pem';key.write_text(value['fixtureReviewerPublicKeyPEM'])
        for row in rows:
            receipt=row['receipt'];proposal=receipt['proposal'];envelope=receipt['decision'];body=envelope['payload'];evidence=receipt['evidence']
            assert receipt['kind']=='TEST_ONLY_ACCOUNTABLY_RECONCILED_NOMINAL_SCOPE' and receipt['serviceStage']=='RETIRED'
            assert row['receiptSHA256']==jsha(receipt) and receipt['proposalSHA256']==jsha(proposal)==body['proposalSHA256'] and receipt['decisionSHA256']==jsha(envelope)
            assert body['reviewerPrincipal']=='TEST_ONLY_QUALIFICATION_ACTOR' and body['decision']=='RETIRE_NOMINAL_SCOPE_WITHOUT_REPLAY'
            assert proposal['issuedAtMs']<=body['issuedAtMs']<body['expiresAtMs']<=proposal['expiresAtMs'] and proposal['expiresAtMs']-proposal['issuedAtMs']==600000
            assert proposal['sourceManifestSHA256']==value['nativeExecutionAssetManifestSHA256'] and proposal['scope']==receipt['scope']==evidence['scope']
            assert evidence=={k:v for k,v in proposal.items() if k not in ['kind','nonce','issuedAtMs','expiresAtMs']}
            assert evidence['profile']==value['scope'] and evidence['nativeResourceFate']=='ALL_FIVE_ORIGINAL_ISOLATED_PROCESSES_ENDED' and evidence['externalActuationScope']=='NONE_LOCAL_SIMULATOR_ONLY'
            assert row['otherStoreBytesUnchanged'] is True and row['idempotentReplayVerified'] is True and row['actualOriginalWorkerBirthCaptured'] is True
            assert len(row['originalProcessBoundarySHA256'])==len(row['workerCreationEvidenceSHA256'])==64
            for flag in ['commandRetried','ackWritten','plantModified','intentModified','utilityModified','oldAuthorityRestored','newOperatingScopeAuthorized','independentReviewClaimed','domainAdmission']:assert receipt[flag] is False
            before=row['preDispositionInspection'];assert before['serviceScopeStillBlocked'] is True and before['serviceStage']==proposal['expectedServiceStage']
            outcome='COMMITTED_ACK_MISSING_RETAINED' if row['origin']=='F05' else 'COMMITTED_ACK_PRESERVED' if row['origin'] in ['F06','F07','F08','F10-ack-source-removed'] else 'ABORTED_NO_LOCAL_COMMIT'
            assert receipt['outcome']==outcome and before['plantEventCount']==(0 if outcome=='ABORTED_NO_LOCAL_COMMIT' else 1)
            assert receipt['priorServiceEventsSHA256']==proposal['expectedServiceEventsSHA256']
            (temp/'payload').write_bytes(json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode());(temp/'signature').write_bytes(base64.b64decode(envelope['signature'],validate=True))
            subprocess.run([openssl,'dgst','-sha384','-verify',str(key),'-signature',str(temp/'signature'),str(temp/'payload')],check=True,capture_output=True)
            checks+=1
    policy=json.loads(subprocess.check_output(['git','show',unit+':'+prefix+'acceptance/r06-nominal-reconciliation-reviewer-policy.json'],cwd=ROOT));assert policy['reviewers']=={} and policy['commandExecutionAuthorized'] is False;checks+=1
    failed=json.loads((ROOT/finding).read_text());assert failed['firstNativeBatchExitCode']==1 and len(failed['completedBeforeRefusal'])==8 and failed['stoppedAt']=='F09-expire-before-begin'
    assert failed['failedScopeStage']=='PROVISIONED' and failed['failedScopeDispositionCommitted'] is False and failed['allWindowsQualifiedByThisAttempt'] is False;checks+=1
    decision_path=ROOT/'machine_factory/domains/energyInfrastructure/acceptance/ac01-r06-c04-owner-disposition.json'
    assert decision_path.relative_to(ROOT).as_posix() in tracked
    decision=json.loads(decision_path.read_text())
    assert decision['conditionId']=='R06-C04' and decision['explicitUserResponse']=='Accept R06-C04 for the pinned nominal scope'
    assert decision['reviewerIdentity']=='john.teeter@urban.systems' and decision['reviewClass']=='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT'
    assert decision['conditionSatisfiedForAcceptedScope'] is True and decision['acceptedScope']==value['scope']
    assert decision['evidencePath']==rel and decision['evidenceSHA256']==digest((ROOT/rel).read_bytes())
    assert decision['executionInputCommit']==native and decision['executionAssetManifestSHA256']==value['nativeExecutionAssetManifestSHA256']
    for key in ['broaderRecoveryQualified','automaticRecoveryQualified','R06ParentApproved','R06C05Satisfied','AC01Accepted','independentReviewCompleted','signedCertificateIssued','domainAdmission']:assert decision[key] is False
    assert decision['priorConditionDecisionRecordSHA256']==digest((ROOT/prefix/'acceptance/ac01-condition-decisions.json').read_bytes());checks+=1
    return checks

def parent_workflow_disposition(tracked,review_id):
    prefix='machine_factory/domains/energyInfrastructure/';checks=0
    receipt_name=prefix+'acceptance/ac01-'+review_id.lower()+'-parent-owner-disposition.json'
    status_name=prefix+'acceptance/ac01-current-owner-review-status.json'
    assert receipt_name in tracked and status_name in tracked;checks+=1
    receipt=json.loads((ROOT/receipt_name).read_text());status=json.loads((ROOT/status_name).read_text())
    commit=receipt['requestPublicationCommit']
    subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    for name,key in [(receipt['requestPacket'],'requestPacketSHA256'),(receipt['requestIndex'],'requestIndexSHA256')]:
        raw=subprocess.check_output(['git','show',commit+':'+prefix+name],cwd=ROOT)
        assert digest(raw)==receipt[key]==digest((ROOT/prefix/name).read_bytes());checks+=1
    if review_id=='R02':
        assert receipt['explicitUserResponse']=='Accept exact nominal scope with continuing conditions'
        assert receipt['explicitRationaleResponse']=='approved for purposes of proof of entire workflow of domain acceptance'
    else:
        assert review_id in ['R03','R04','R05','R06','R07','R08'] and receipt['explicitUserResponse']=='Accept nominal workflow-proof scope with continuing conditions'
        assert receipt['explicitRationaleResponse'] is None and receipt['purposeContextUse']=='PRIOR_EXPLICIT_PURPOSE_NOT_NEW_'+review_id+'_STATEMENT'
        assert digest((ROOT/prefix/receipt['purposeContextReceipt']).read_bytes())==receipt['purposeContextReceiptSHA256']
    checks+=1
    assert receipt['engineeringCompetenceEstablished'] is False and receipt['relevantExperienceProvided'] is None;checks+=1
    assert receipt['disposition']=='ACCEPT_EXACT_NOMINAL_SCOPE_WITH_CONTINUING_CONDITIONS_FOR_WORKFLOW_PROOF';checks+=1
    assert status['sourcePins']['acceptance/ac01-'+review_id.lower()+'-parent-owner-disposition.json']==digest((ROOT/receipt_name).read_bytes());checks+=1
    assert status['ownerWorkflowDecisionsRecorded']==7 and status['pendingWorkflowProofReviews']==[];checks+=1
    for key in ['executionAuthorized','completeCaseExecuted','caseBaselineUpdated','caseAccepted','independentReviewCompleted','signedCertificateIssued','domainAdmission']:
        assert receipt[key] is False
        if key in status:assert status[key] is False
        checks+=1
    rows={r['id']:r for r in receipt['continuingConditionDispositions']}
    assert rows[review_id+('-C05' if review_id in ['R04','R05','R06','R07','R08'] else '-C04')]['status']=='OPEN';checks+=1
    if review_id=='R03':assert rows['R03-C05']['status']=='SATISFIED'
    if review_id=='R04':
        assert receipt['meteringBasis']['quantumWh']=='0.01' and receipt['meteringBasis']['physicalMeasurementUncertainty']=='NOT_QUALIFIED'
        assert receipt['meteringBasis']['electricityCarbonIntensity']=='UNCOMPUTED'
    if review_id=='R05':
        assert receipt['protectionBasis']['discreteCutoffAfterTripMs']==725 and receipt['protectionBasis']['islandFrequencyStatus']=='UNKNOWN'
        assert receipt['protectionBasis']['uninterruptedServiceQualified'] is False and receipt['protectionBasis']['physicalContactIndependenceQualified'] is False
        assert digest((ROOT/prefix/receipt['protectionAssessment']).read_bytes())==receipt['protectionAssessmentSHA256']
    if review_id=='R06':
        assert rows['R06-C04']['status']=='SATISFIED_EXACT_PINNED_NOMINAL_SCOPE'
        assert receipt['lifecycleBasis']['acceptedRecoveryScope']=='PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION'
        assert receipt['lifecycleBasis']['automaticRetryAllowed'] is False and receipt['lifecycleBasis']['automaticRegrantAllowed'] is False
        assert receipt['lifecycleBasis']['laterStepRecoveryQualified'] is False and receipt['lifecycleBasis']['deployedRecoveryQualified'] is False
        assert digest((ROOT/prefix/receipt['recoveryConditionReceipt']).read_bytes())==receipt['recoveryConditionReceiptSHA256']
    if review_id=='R07':
        assert digest((ROOT/prefix/receipt['applicabilitySupplement']).read_bytes())==receipt['applicabilitySupplementSHA256']
        assert receipt['responseChannel']=='DIRECT_USER_CHAT_AFTER_REQUESTED_QUESTION_REPOST'
        assert receipt['integrationBasis']['qualifiedOasisOperations']==[] and receipt['integrationBasis']['nativeSoapWsdlToolchainRequired'] is False
        assert receipt['integrationBasis']['oasisWireConformanceQualified'] is False and receipt['integrationBasis']['liveSpecialistCertificationQualified'] is False
    if review_id=='R08':
        prior_commit=receipt['priorWorkflowReviewStatusPublicationCommit']
        subprocess.run(['git','merge-base','--is-ancestor',prior_commit,'HEAD'],cwd=ROOT,check=True)
        prior_raw=subprocess.check_output(['git','show',prior_commit+':'+status_name],cwd=ROOT)
        assert digest(prior_raw)==receipt['priorWorkflowReviewStatusFileSHA256'] and json.loads(prior_raw)==receipt['priorWorkflowReviewStatus'];checks+=1
        prior=receipt['priorWorkflowReviewStatus']
        assert prior['ownerWorkflowDecisionsRecorded']==6 and prior['pendingWorkflowProofReviews']==['R08'];checks+=1
        for name,pin in prior['sourcePins'].items():
            assert digest((ROOT/prefix/name).read_bytes())==pin;checks+=1
        assert receipt['executionPreparationBasis']['signedExecutionReviewRequired'] is True
        assert receipt['executionPreparationBasis']['fixturePRE03ApprovalEstablished'] is False
        assert all(rows['R08-C%02d'%i]['status']=='OPEN' for i in [3,4,5]);checks+=1
    return checks


def main():
    index=json.loads(local('artifact-index.json'));checks=0
    tracked=set(subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0'))
    for item in index['artifacts']:
        rel=(HANDOFF/item['repositoryPath']).relative_to(ROOT).as_posix()
        assert rel in tracked,'Indexed handoff asset is not tracked: '+rel
        assert digest(local(item['repositoryPath']))==item['sha256'],item['repositoryPath'];checks+=1
    for item in index['originalPacketReconstruction']:
        if 'repositoryPath' in item:raw=local(item['repositoryPath'])
        else:
            subprocess.run(['git','merge-base','--is-ancestor',item['gitCommit'],'HEAD'],cwd=ROOT,check=True)
            raw=subprocess.check_output(['git','show',item['gitCommit']+':'+item['gitPath']],cwd=ROOT)
        assert digest(raw)==item['sha256'],item['packetPath'];checks+=1
    checks+=r01_boundary_packet(tracked)
    checks+=r06_first_window_packet(tracked)
    checks+=r06_pre_intake_packet(tracked)
    checks+=r06_action_pending_packet(tracked)
    checks+=r06_intent_pending_packet(tracked)
    checks+=r06_plant_committed_packet(tracked)
    checks+=r06_intent_ack_packet(tracked)
    checks+=r06_service_ack_packet(tracked)
    checks+=r06_source_removed_packet(tracked)
    checks+=r06_authority_fault_packet(tracked)
    checks+=r06_restart_scope_packet(tracked)
    checks+=r06_reconciliation_packet(tracked)
    checks+=r06_preintent_utility_packet(tracked)
    checks+=r06_removal_witness_packet(tracked)
    checks+=r06_cleanup_inventory_packet(tracked)
    checks+=r06_nominal_reconciliation_packet(tracked)
    complete=runpy.run_path(str(ROOT/'scripts/verify-ac01-complete-runner.py'))
    assert complete['EVIDENCE'].relative_to(ROOT).as_posix() in tracked,'Complete rehearsal evidence must be tracked'
    checks+=complete['verify'](json.loads(complete['EVIDENCE'].read_text()))['checks']
    for review_id in ['R02','R03','R04','R05','R06','R07','R08']:checks+=parent_workflow_disposition(tracked,review_id)
    prepared=runpy.run_path(str(ROOT/'scripts/verify-ac01-prepared-contract.py'))
    assert prepared['PACKET'].relative_to(ROOT).as_posix() in tracked,'Prepared execution contract must be tracked'
    assert prepared['ARCHIVED_SOURCE'].relative_to(ROOT).as_posix() in tracked,'Archived source binding must be tracked'
    checks+=prepared['verify'](json.loads(prepared['PACKET'].read_text()),archived=True)['checks']
    rotation=runpy.run_path(str(ROOT/'scripts/verify-ac01-key-rotation.py'))
    assert rotation['PACKET'].relative_to(ROOT).as_posix() in tracked,'Rotation proof must be tracked'
    checks+=rotation['verify'](json.loads(rotation['PACKET'].read_text()))['checks']
    nominal=runpy.run_path(str(ROOT/'scripts/verify-ac01-nominal-run.py'))
    assert nominal['EVIDENCE'].relative_to(ROOT).as_posix() in tracked,'Reviewed nominal evidence must be tracked'
    checks+=nominal['verify'](json.loads(nominal['EVIDENCE'].read_text()))['checks']
    acceptance=runpy.run_path(str(ROOT/'scripts/verify-ac01-nominal-acceptance.py'))
    assert acceptance['RECEIPT'].relative_to(ROOT).as_posix() in tracked,'Owner acceptance receipt must be tracked'
    assert acceptance['PROPOSAL'].relative_to(ROOT).as_posix() in tracked,'Baseline proposal must be tracked'
    checks+=acceptance['verify'](json.loads(acceptance['RECEIPT'].read_text()),json.loads(acceptance['PROPOSAL'].read_text()))['checks']
    scoped=runpy.run_path(str(ROOT/'scripts/materialize-ac01-nominal-baseline.py'))
    assert scoped['TARGET'].relative_to(ROOT).as_posix() in tracked,'Scoped baseline must be tracked'
    checks+=scoped['verify'](json.loads(acceptance['RECEIPT'].read_text()),json.loads(acceptance['PROPOSAL'].read_text()),json.loads(scoped['TARGET'].read_text()))['checks']
    rehearsal=runpy.run_path(str(ROOT/'scripts/verify-energy-test-admission.py'))
    assert rehearsal['EVIDENCE'].relative_to(ROOT).as_posix() in tracked,'Test admission evidence must be tracked'
    checks+=rehearsal['verify'](json.loads(rehearsal['EVIDENCE'].read_text()))['checks']
    print(json.dumps({'result':'PASS','checks':checks,'usesOriginalWorktreePaths':False,'verification':'BYTE_INTEGRITY_NOT_APPROVAL'}))
if __name__=='__main__':main()
