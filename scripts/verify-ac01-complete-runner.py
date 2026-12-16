#!/usr/bin/env python3
"""Portable rehearsal integrity; does not recreate private execution or review."""
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'docs/handoffs/energy-infrastructure/ac01-complete-runner-rehearsal-evidence.json'
PREFIX = 'machine_factory/domains/energyInfrastructure/'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_native_observations(value, require):
    """Shared observed joins; no reviewer, fixture or acceptance disposition."""
    result=value['result'];contract=result['contract'];validation=result['validation']
    names = contract['runtimeInputs']['voters'];owners = value['owners']
    require(len(names)==len(set(names))==5 and validation['voters']==names and validation['followers']==[], 'Five-voter profile differs')
    require(len(owners)==5 and len({o['writerRevision'] for o in owners})==5, 'Distinct owner coverage differs')
    journal = value['journalSummary']
    require([e['sequence'] for e in journal]==list(range(1,8)) and [e['operation'] for e in journal]==['STEP']*5+['ELECTRICAL_FREQUENCY_STEP','PCC_PROTECTION_TRIP'], 'Journal coverage differs')
    require(all(b['previousSHA256']==a['eventSHA256'] for a,b in zip(journal,journal[1:])), 'Journal chain differs')
    for step, owner in enumerate(owners):
        require(owner['votingProfile']==contract['profile'] and owner['voters']==names and owner['followers']==[], 'Owner profile differs')
        require(len(owner['audit'])==5 and len(owner['trace'])==25, 'Native decision coverage differs')
        require([e['sequence'] for e in owner['trace']]==list(range(1,26)), 'Trace order differs')
        require([e['method'] for e in owner['audit']]==['attempt_simulation','deliver','attempt_simulation','attempt_simulation','attempt_simulation'], 'Decision order differs')
        for index,event in enumerate(owner['audit']):
            require(event['result']=='AGREES' and event['voters']==names and set(event['memberResults'])==set(names), 'Missing or disagreeing voter')
            values = [event['memberResults'][name] for name in names]
            require(all(v==values[0] for v in values), 'Native disagreement')
            trace = owner['trace'][index*5:index*5+5]
            require([t['member'] for t in trace]==names, 'Trace member differs')
            require(all(t['method']==event['method'] and t['result']==event['memberResults'][t['member']] and t['finishedMonotonicNs']>=t['startedMonotonicNs'] for t in trace), 'Trace/audit join differs')
        require(owner['intent']['state']=='ACKNOWLEDGED' and owner['intent']['receiptSHA256']==owner['readbackSHA256'], 'Actual ACK readback differs')
        require(owner['command']['id']=='ac01.utility.'+str(step) and owner['eventSHA256']==journal[step]['eventSHA256'], 'Command/journal join differs')
        require(owner['utilityEnvelope']['statement']==owner['utilityRequest']['statement']==owner['utilityState']['lastReceipt']['statement'], 'Utility statement join differs')
        require(owner['utilityState']['nextStep']==step+1, 'Utility cursor differs')
        require(owner['serviceStage']=='RETIRED' and owner['sourceExpired'] is True and owner['sourceRemoved'] is True, 'Source lifecycle incomplete')
        require(owner['serviceEvents']==['NATIVE_SOURCE_PROVISIONED','GOVERNED_ACTION_PENDING','ACTUAL_ACTION_ACKNOWLEDGED','ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED'], 'Service event order differs')
        require(all(owner['utilityTransport'][side]['tlsVersion']=='TLSv1.3' for side in ['client','server']), 'Utility TLS differs')
    final = value['finalTrip']
    require(final['pccPosition']=='OPEN' and final['frequencyHz'] is None and final['criticalServedW']==0, 'Unsupported continuity claim')
    require(abs(final['unservedEnergyWh']-validation['protectionOracle']['totalUnservedEnergyWhAtWindowEnd'])<1e-9, 'Finite service loss differs')


def verify(value, openssl=None):
    checks = 0
    def require(condition, message):
        nonlocal checks
        if not condition:raise ValueError(message)
        checks += 1
    require(value['kind']=='AC01_COMPLETE_RUNNER_FIXTURE_REHEARSAL_PORTABLE_EVIDENCE', 'Wrong packet')
    require('/Users/' not in json.dumps(value) and 'PRIVATE KEY' not in json.dumps(value), 'Private content')
    commit = value['executionInputCommit']
    require(len(commit)==40 and all(c in '0123456789abcdef' for c in commit), 'Invalid input commit')
    subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'HEAD'], cwd=ROOT, check=True)
    archive = subprocess.check_output(['git', 'archive', commit, PREFIX], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        manifest_raw = tar.extractfile(PREFIX+'asset-manifest.json').read()
        require(sha(manifest_raw)==value['executionAssetManifestSHA256'], 'Executed manifest differs')
        manifest = json.loads(manifest_raw)
        for entry in manifest['files']:
            raw = tar.extractfile(PREFIX+entry['path']).read()
            require(sha(raw)==entry['sha256'] and len(raw)==entry['bytes'], 'Executed asset differs: '+entry['path'])
        baseline = tar.extractfile(PREFIX+'acceptance/cases.json').read()
        require(sha(baseline)==value['acceptanceCaseBaselineSHA256'], 'Original case baseline differs')
    require(sha((ROOT/PREFIX/'acceptance/cases.json').read_bytes())==value['acceptanceCaseBaselineSHA256'], 'Case baseline was promoted')
    result = value['result'];contract = result['contract'];admission = result['admission']
    require(sha(canonical(contract))==result['contractSHA256']==admission['contractSHA256'], 'Contract join differs')
    envelope = value['fixtureReviewEnvelope'];body = envelope['payload']
    require(sha(canonical(envelope))==admission['decisionSHA256'], 'Fixture envelope differs')
    require(body['contractSHA256']==result['contractSHA256'] and body['qualificationFixture'] is True, 'Fixture scope differs')
    require(body['reviewerPrincipal']==admission['reviewerPrincipal']=='TEST_ONLY_COMPLETE_RUNNER_QUALIFIER', 'Actual reviewer substituted')
    require(set(body['parentReviews'])=={'R02','R03','R04','R05','R06','R07','R08'}, 'Parent fixture coverage differs')
    public = value['fixturePublicKeyPEM'].encode()
    require(sha(public)==value['fixturePublicKeySHA256'], 'Fixture public key differs')
    openssl = openssl or shutil.which('openssl')
    if not openssl:raise ValueError('OpenSSL required for recorded fixture signature verification')
    with tempfile.TemporaryDirectory(prefix='ac01-portable-') as directory:
        p = Path(directory);(p/'public').write_bytes(public);(p/'body').write_bytes(canonical(body))
        (p/'signature').write_bytes(base64.b64decode(envelope['signature'], validate=True))
        verified = subprocess.run([str(openssl),'dgst','-sha384','-verify',str(p/'public'),'-signature',str(p/'signature'),str(p/'body')],capture_output=True)
        require(verified.returncode==0, 'Recorded fixture signature differs')
    # This verifies the signature at recorded completion, not current approval validity.
    require(body['issuedAtMs']<=result['completedAtMs']<body['expiresAtMs'], 'Review expired before recorded completion')
    require(result['executionStatus']=='QUALIFICATION_REHEARSAL_COMPLETE' and value['exitCode']==2, 'Rehearsal promoted')
    require(result['completeWorkflowObserved'] is True and result['qualificationFixture'] is True, 'Missing fixture classification')
    for key in ['completeCaseExecuted','caseAccepted','independentCertification','domainAdmission']:
        require(value[key] is False and result[key] is False, 'Acceptance promotion: '+key)
    require(result['caseBaselineUpdated'] is False and result['completeAcceptancePassesAdded']==0 and result['commandRetried'] is False, 'Baseline/retry promotion')
    validation = result['validation'];rows = validation['criteria']
    require([r['id'] for r in rows]==contract['criteria'] and len(rows)==10, 'Criterion coverage differs')
    require(all(r['status']==('FIXTURE_REVIEW_ONLY_NOT_APPROVED' if r['id']=='PRE03' else 'OBSERVED_PASS_FIXTURE_REHEARSAL') for r in rows), 'Fixture review promoted')
    require(validation['independentElectricalChecks']==1435 and validation['independentRampNumericChecks']==886, 'Oracle coverage differs')
    verify_native_observations(value,require)
    return {'result':'PASS','checks':checks,'usesOriginalWorktreePaths':False,'verification':value['verification'],'completeCaseExecuted':False,'domainAdmission':False}


if __name__=='__main__':
    print(json.dumps(verify(json.loads(EVIDENCE.read_text()))))
