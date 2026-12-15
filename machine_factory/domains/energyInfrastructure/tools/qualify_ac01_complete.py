#!/usr/bin/env python3
"""Explicit fixture-only native rehearsal; never supplies owner review or acceptance."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import time
import uuid
from ac01_complete_review import execution_contract, digest, SCOPE
from ac01_review_overlay import canonical, sha
from run_ac01_complete import execute, write_new
from run_authenticated_joint import arguments, check_work


def qualify(args):
    check_work(args)
    directory = args.fixture_directory.resolve()
    if directory.exists() or any((p/'.git').exists() for p in [directory, *directory.parents]):
        raise ValueError('Fresh private out-of-source fixture directory required')
    directory.mkdir(mode=0o700)
    key = directory/'TEST_ONLY_PRIVATE.key';public = directory/'TEST_ONLY_PUBLIC.pem'
    subprocess.run([args.openssl, 'genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:P-384', '-out', str(key)], check=True, capture_output=True)
    key.chmod(0o600)
    subprocess.run([args.openssl, 'pkey', '-in', str(key), '-pubout', '-out', str(public)], check=True, capture_output=True)
    contract, overlay = execution_contract(args)
    write_new(directory/'execution-contract.json', {'contract':contract,'overlay':overlay})
    principal = 'TEST_ONLY_COMPLETE_RUNNER_QUALIFIER'
    policy = {'kind':'TRUSTED_AC01_COMPLETE_REVIEW_POLICY','maxApprovalLifetimeMs':3600000,
              'reviewers':{principal:{'enabled':True,'reviewClass':'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT',
                'mayAuthorizeNominalSimulation':True,'qualificationOnly':True,'allowQualificationFixture':True,
                'publicKeyFile':str(public),'publicKeyFileSHA256':sha(public.read_bytes())}}}
    now = int(time.time()*1000)
    body = {'kind':'AC01_NOMINAL_EXECUTION_REVIEW_DECISION','decisionId':str(uuid.uuid4()),
            'decision':'AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION','scope':SCOPE,
            'reviewerPrincipal':principal,'reviewClass':'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT',
            'contractSHA256':digest(contract),'overlaySHA256':overlay['overlaySHA256'],
            'conditionsSHA256':digest(overlay['conditions']),
            'parentReviews':{n:'ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS' for n in overlay['pendingParentReviews']},
            'competenceStatement':'Automated qualification fixture; no actual engineering competence or review is asserted.',
            'conflictStatement':'Fixture created by the implementation author; not John Teeter or an independent reviewer.',
            'rationale':'Test the native complete-runner path while preserving all real acceptance gates.',
            'issuedAtMs':now,'expiresAtMs':now+3600000,'qualificationFixture':True}
    payload = directory/'payload';payload.write_bytes(canonical(body));payload.chmod(0o600)
    signature = subprocess.run([args.openssl,'dgst','-sha384','-sign',str(key),str(payload)], check=True, capture_output=True).stdout
    args.review_policy = directory/'fixture-policy.json';args.review_decision = directory/'fixture-decision.json'
    write_new(args.review_policy,policy)
    write_new(args.review_decision,{'payload':body,'signature':base64.b64encode(signature).decode()})
    args.qualification_rehearsal = True;args.validate_only = False
    result = execute(args)
    if result['completeCaseExecuted'] is not False or result['executionStatus'] != 'QUALIFICATION_REHEARSAL_COMPLETE':
        raise ValueError('Fixture rehearsal promoted complete-case acceptance')
    return result


if __name__ == '__main__':
    parser = arguments();parser.description = __doc__
    parser.add_argument('--fixture-directory',type=Path,required=True)
    parser.add_argument('--execution-id',default=str(uuid.uuid4()))
    parser.add_argument('--openssl',default=shutil.which('openssl'))
    result = qualify(parser.parse_args())
    print(json.dumps({k:result[k] for k in ('executionStatus','completeWorkflowObserved','completeCaseExecuted','caseAccepted','domainAdmission')}))
    raise SystemExit(2)
