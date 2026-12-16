#!/usr/bin/env python3
"""Archived signed nominal-run evidence; not replay, current authority or acceptance."""
import hashlib
import base64
import shutil
import ssl
import tempfile
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PREFIX='machine_factory/domains/energyInfrastructure/'
EVIDENCE=ROOT/'docs/handoffs/energy-infrastructure/ac01-reviewed-nominal-run-evidence.json'
sys.path.insert(0,str(ROOT/PREFIX/'tools'))
from ac01_complete_review import verify_execution_review
from ac01_review_overlay import canonical


def sha(raw):return hashlib.sha256(raw).hexdigest()


def verify(value,openssl=None):
    checks=0
    def require(ok,message):
        nonlocal checks
        if not ok:raise ValueError(message)
        checks+=1
    require(value['kind']=='AC01_OWNER_REVIEWED_NOMINAL_WORKFLOW_RUN_PORTABLE_EVIDENCE','Wrong reviewed evidence kind')
    require(value['verification']=='ARCHIVED_SIGNED_REVIEW_AND_RECORDED_OBSERVATION_INTEGRITY_NOT_REEXECUTION_OR_ACCEPTANCE','Unsupported verification claim')
    text=json.dumps(value)
    require('/Users/' not in text and '/private/' not in text and 'PRIVATE KEY' not in text,'Private content published')
    commit=value['executionInputCommit']
    require(len(commit)==40 and all(c in '0123456789abcdef' for c in commit),'Invalid executed source identity')
    subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=ROOT,check=True)
    archive=subprocess.check_output(['git','archive',commit,PREFIX],cwd=ROOT)
    result=value['result'];contract=result['contract'];admission=result['admission']
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        raw=tar.extractfile(PREFIX+'asset-manifest.json').read();manifest=json.loads(raw)
        require(sha(raw)==value['executionAssetManifestSHA256'],'Executed manifest changed')
        pins={'asset-manifest.json':sha(raw)}
        for entry in manifest['files']:
            data=tar.extractfile(PREFIX+entry['path']).read()
            require(sha(data)==entry['sha256'] and len(data)==entry['bytes'],'Executed source asset differs: '+entry['path'])
            pins[entry['path']]=sha(data)
        require(sha(canonical(pins))==contract['packageSHA256'],'Contract/executed package differs')
        baseline=tar.extractfile(PREFIX+'acceptance/cases.json').read()
        require(sha(baseline)==value['acceptanceCaseBaselineSHA256'],'Executed case baseline differs')
        key_path=PREFIX+'acceptance/issuer-public-keys/john-teeter-public-20261216.pem'
        public=tar.extractfile(key_path).read()
    require(sha((ROOT/PREFIX/'acceptance/cases.json').read_bytes())==value['acceptanceCaseBaselineSHA256'],'Baseline acceptance was inferred')
    rotation=json.loads(subprocess.check_output(['git','show',commit+':docs/handoffs/energy-infrastructure/ac01-nominal-key-rotation-20261216.json'],cwd=ROOT))
    keysha=sha(public)
    require(keysha==value['reviewPublicKeySHA256']==rotation['newPublicKeyFileSHA256'],'Owner key rotation binding differs')
    require(sha((ROOT/key_path).read_bytes())==keysha,'Historical verification public key differs')
    require(sha(canonical(contract))==result['contractSHA256']==admission['contractSHA256'],'Contract/admission join differs')
    envelope=value['executionReviewEnvelope'];body=envelope['payload']
    require(sha(canonical(envelope))==admission['decisionSHA256'],'Signed review envelope differs')
    projection=value['executionPolicyProjection']
    require(projection['kind']=='TRUSTED_AC01_COMPLETE_REVIEW_POLICY' and set(projection['reviewers'])=={'john.teeter@urban.systems'},'Wrong owner trust projection')
    principal='john.teeter@urban.systems';reviewer=projection['reviewers'][principal]
    require(reviewer['publicKeyFileSHA256']==keysha and 'publicKeyFile' not in reviewer,'Public projection must omit local paths')
    require(value['originalExecutionPolicySHA256']==admission['policySHA256'],'Original policy commitment differs')
    # This reconstructed path is for archived verification only. Its canonical policy
    # digest is deliberately not presented as the original private policy's digest.
    policy=json.loads(json.dumps(projection));policy['reviewers'][principal]['publicKeyFile']=str(ROOT/key_path)
    review=verify_execution_review(contract,value['executionOverlay'],envelope,policy,
        openssl=openssl or __import__('shutil').which('openssl'),now_ms=result['completedAtMs'],rehearsal=False)
    require(review['reviewerPrincipal']==admission['reviewerPrincipal']==principal,'Owner identity differs')
    require(review['reviewClass']==admission['reviewClass']=='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','Independent review falsely inferred')
    require(body['issuedAtMs']<=result['completedAtMs']<body['expiresAtMs'],'Review expired before completion')
    require(result['executionStatus']=='EXECUTED_COMPLETE_SIMULATION_PASS' and value['exitCode']==0,'No successful genuine reviewed execution')
    require(result['qualificationFixture'] is False and result['completeCaseExecuted'] is True and value['completeCaseExecuted'] is True,'Fixture/partial result promoted')
    require(result['completeWorkflowObserved'] is True and result['validationOnly'] is False and result['adapterCallsThisInvocation']==5,'No fresh complete command path')
    for flag in ('caseAccepted','independentCertification','domainAdmission'):
        require(value[flag] is False and result[flag] is False,'Run cannot promote '+flag)
    for flag in ('independentEngineeringReviewCompleted','currentEngineMainQualified','liveSpecialistsQualifiedByThisRun','physicalEquipmentQualified'):
        require(value[flag] is False,'Unsupported broader qualification: '+flag)
    require(result['caseBaselineUpdated'] is False and result['completeAcceptancePassesAdded']==0 and result['commandRetried'] is False,'Acceptance or retry inferred')
    require(value['runtimeInputClass']=='PINNED_REFERENCE_NATIVE_CORES_NOT_CURRENT_DEPLOYED_RELEASE_QUALIFICATION','Runtime class widened')
    validation=result['validation'];rows=validation['criteria']
    require([r['id'] for r in rows]==contract['criteria'] and len(rows)==10,'Ten criteria required')
    require(all(r['status']=='OBSERVED_PASS_REVIEWED_SIMULATION' for r in rows),'Unobserved or unreviewed criterion')
    require(validation['independentElectricalChecks']==1435 and validation['independentRampNumericChecks']==886,'Oracle coverage differs')
    require(value['nativeBundleCanonicalSHA256']==result['nativeBundleSHA256'],'Native observation commitment differs')
    require(value['readOnlyValidation']['result']=='PASS' and value['readOnlyValidation']['adapterCallsThisInvocation']==0,'Read-only actual-store confirmation missing')
    require(value['currentExecutionAuthorityGrantedByThisPacket'] is False,'Archived review grants no current authority')
    common=runpy.run_path(str(ROOT/'scripts/verify-ac01-complete-runner.py'))
    common['verify_native_observations'](value,require)
    for step,owner in enumerate(value['owners']):
        envelope=owner['utilityEnvelope'];statement=envelope['statement'];receipt=owner['utilityRequest']
        require(sha(canonical(envelope))==receipt['requestSHA256'],'Utility envelope commitment differs')
        require(statement['step']==receipt['step']==step and statement['scenarioSHA256']==contract['scenarioSHA256'],'Utility scenario/step differs')
        require(statement['commandId']==owner['command']['id'] and statement['storagePowerKw']==owner['command']['storagePowerKw']
                and statement['stateSHA256']==owner['command']['expectedStateSHA256'],'Signed utility/command differs')
        require(body['issuedAtMs']<=statement['issuedAtMs']<=result['completedAtMs'],'Utility outside reviewed execution window')
        certificate=owner['utilityCertificatePEM']
        require(sha(ssl.PEM_cert_to_DER_cert(certificate))==receipt['signerSHA256']
                ==owner['utilityTransport']['client']['peerCertificateSHA256'],'Utility authenticated identity differs')
        require(owner['utilityTransport']['server']['peerCertificateSHA256']==value['utilityConsumerSHA256'],'Utility consumer identity differs')
        with tempfile.TemporaryDirectory(prefix='ac01-public-utility-') as directory:
            path=Path(directory);(path/'certificate').write_text(certificate)
            public=subprocess.check_output([openssl or shutil.which('openssl'),'x509','-in',str(path/'certificate'),'-pubkey','-noout'])
            (path/'public').write_bytes(public);(path/'payload').write_bytes(canonical(statement))
            (path/'signature').write_bytes(base64.b64decode(envelope['signature'],validate=True))
            checked=subprocess.run([openssl or shutil.which('openssl'),'dgst','-sha384','-verify',str(path/'public'),
                '-signature',str(path/'signature'),str(path/'payload')],capture_output=True,timeout=10)
        require(checked.returncode==0,'Recorded utility signature differs')
    return {'result':'PASS','checks':checks,'verification':'ARCHIVED_SIGNED_REVIEW_AND_RECORDED_OBSERVATION_INTEGRITY_NOT_REEXECUTION_OR_ACCEPTANCE',
            'completeCaseExecuted':True,'caseAccepted':False,'currentExecutionAuthority':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(verify(json.loads(EVIDENCE.read_text()))))
