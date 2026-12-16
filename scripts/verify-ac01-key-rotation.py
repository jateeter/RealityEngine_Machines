#!/usr/bin/env python3
"""Verify public rotation evidence; no private key, enrollment or execution."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'docs/handoffs/energy-infrastructure/ac01-nominal-key-rotation-20261216.json'
OLD='bec061475c271fade930b4a7228f5c2d1c3a6d23acab76a23a27cb89e6c5803c'
NEW='8698aa6951d60724298449e8ec7a54e11869a2cd2f21c891ebb0869ffd1ed0b3'


def verify(value,root=ROOT,openssl=None):
    root=Path(root);checks=0
    def require(ok,message):
        nonlocal checks
        if not ok:raise ValueError(message)
        checks+=1
    require(value['kind']=='AC01_OWNER_APPROVED_NOMINAL_EXECUTION_KEY_ROTATION','Wrong rotation record')
    require(value['principal']=='john.teeter@urban.systems' and value['reviewClass']=='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','Wrong accountable role')
    require(value['scope']=='PINNED_NOMINAL_FIVE_STEP_SIMULATION','Execution scope widened')
    require(value['ownerDirection']=='Verified OK. Continue with the documented key rotation and the nominal workflow-proof signing.','Explicit owner rotation direction required')
    for flag in ('nominalDecisionSigned','executionAuthorized','defaultExecutionReviewerEnrollmentChanged',
                 'privateKeyAccessedByAssistant','caseAccepted','independentCertification','domainAdmission'):
        require(value[flag] is False,'Rotation cannot promote '+flag)
    require(value['oldKeyDisposition']=='RETAIN_FOR_HISTORICAL_VERIFICATION_NOT_SELECTED_FOR_FUTURE_NOMINAL_EXECUTION','Historical key disposition changed')
    require(value['organizationalCertificationPolicy']=='UNCHANGED_NOT_ROTATED_BY_THIS_EXECUTION_ONLY_DECISION','Certification authority widened')
    for name,pin in [('old',OLD),('new',NEW)]:
        relative=value[name+'PublicKeyPath'];path=(root/relative).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file() and not (root/relative).is_symlink(),'Public key must be within source')
        require(value[name+'PublicKeyFileSHA256']==pin and hashlib.sha256(path.read_bytes()).hexdigest()==pin,'Public-key fingerprint differs')
    policy=json.loads((root/'docs/handoffs/energy-infrastructure/ac01-execution-policy.DISABLED.json').read_text())
    reviewer=policy['reviewers'][value['principal']]
    require(reviewer['publicKeyFile']==value['newPublicKeyPath'] and reviewer['publicKeyFileSHA256']==NEW,'Execution template selects another key')
    require(reviewer['enabled'] is False and reviewer['mayAuthorizeNominalSimulation'] is False
            and reviewer['reviewClass']==value['reviewClass'],'Execution policy must remain disabled')
    domain=root/'machine_factory/domains/energyInfrastructure/acceptance'
    require(json.loads((domain/'ac01-complete-review-policy.json').read_text())['reviewers']=={},'Default trust enrollment changed')
    issuer=json.loads((domain/'specialist-certification-policy.json').read_text())['issuers'][value['principal']]
    require(issuer['publicKeyFileSHA256']==OLD,'Organizational certification key changed')
    proof=value['proofOfPossession'];challenge=base64.b64decode(proof['challengeBase64'],validate=True)
    signature=base64.b64decode(proof['signatureBase64'],validate=True)
    require(0<len(challenge)<=1024 and 0<len(signature)<=1024,'Bounded public proof required')
    require(proof['algorithm']=='ECDSA_P384_SHA384' and proof['verification']=='VERIFIED_OK_INDEPENDENTLY_RECHECKED','Unsupported proof type')
    require(hashlib.sha256(challenge).hexdigest()==proof['challengeSHA256'],'Challenge changed')
    with tempfile.TemporaryDirectory(prefix='ac01-public-rotation-') as directory:
        p=Path(directory);(p/'challenge').write_bytes(challenge);(p/'signature').write_bytes(signature)
        result=subprocess.run([openssl or shutil.which('openssl'),'dgst','-sha384','-verify',str(root/value['newPublicKeyPath']),
            '-signature',str(p/'signature'),str(p/'challenge')],capture_output=True,timeout=10)
    require(result.returncode==0,'Unverified possession signature')
    return {'result':'PASS','checks':checks,'verification':'PUBLIC_KEY_ROTATION_INTEGRITY_AND_POSSESSION_NOT_EXECUTION_AUTHORIZATION',
            'privateKeyAccessed':False,'executionAuthorized':False,'domainAdmission':False}


if __name__=='__main__':print(json.dumps(verify(json.loads(PACKET.read_text()))))
