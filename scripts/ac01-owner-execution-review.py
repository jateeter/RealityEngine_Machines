#!/usr/bin/env python3
"""Operator-owned nominal execution review; never dispatches or accepts a case."""
import argparse
import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tempfile
import uuid

REPO = Path(__file__).resolve().parents[1]
DOMAIN = REPO/'machine_factory/domains/energyInfrastructure'
sys.path.insert(0, str(DOMAIN/'tools'))
from ac01_complete_review import execution_contract, digest, verify_execution_review
from ac01_review_overlay import canonical, sha
from run_authenticated_joint import arguments
from run_ac01_complete import private_json, write_new
import runpy

PACKETS = REPO/'docs/handoffs/energy-infrastructure'


def current_inputs(command, prepared):
    """Parse only the existing preparation command; do not execute a subprocess."""
    if not isinstance(command, list) or not all(isinstance(x, str) for x in command):
        raise ValueError('Original preparation argument array required')
    if len(command) < 3 or Path(command[1]).resolve() != DOMAIN/'tools/run_ac01_complete.py':
        raise ValueError('Original separate runner command required')
    if '--prepare-review-contract' not in command or any(x in command for x in
            ('--review-decision', '--review-policy', '--qualification-rehearsal', '--validate-only')):
        raise ValueError('Preparation-only source command required')
    parser = arguments()
    parser.add_argument('--execution-id', required=True)
    parser.add_argument('--openssl', required=True)
    parser.add_argument('--prepare-review-contract', type=Path)
    args = parser.parse_args(command[2:])
    if args.work_dir.exists():raise ValueError('Fresh unstarted execution scope required')
    contract, overlay = execution_contract(args)
    if (contract != prepared['contract'] or overlay != prepared['overlay']
            or digest(contract) != prepared['contractSHA256']):
        raise ValueError('Execution inputs changed: prepare and review a new contract')
    return args


def signed_review(prepared, draft, disabled, *, private_key, competence, openssl,
                  lifetime_ms=3600000, now_ms=None):
    """Called only after the operator explicitly chooses signing and enrollment."""
    if not isinstance(competence, str) or not competence.strip() or len(competence)>4000:
        raise ValueError('Reviewer-supplied competence and limits statement required')
    if type(lifetime_ms) is not int or not 1 <= lifetime_ms <= 3600000:
        raise ValueError('At most one hour of execution authority permitted')
    body = deepcopy(draft['payload']);policy = deepcopy(disabled)
    if (draft.get('signature') != '' or body['decision'] != 'DRAFT_NOT_AUTHORIZED'
            or body['reviewClass'] != 'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT'
            or body['qualificationFixture'] is not False
            or body['scope'] != 'PINNED_NOMINAL_FIVE_STEP_SIMULATION'):
        raise ValueError('Unsigned author/owner nominal draft required')
    for field, expected in [('contractSHA256',prepared['contractSHA256']),
            ('overlaySHA256',prepared['contract']['overlaySHA256']),
            ('conditionsSHA256',prepared['contract']['conditionsSHA256'])]:
        if body[field] != expected:raise ValueError('Draft contract binding differs')
    principal=body['reviewerPrincipal'];reviewer=policy['reviewers'][principal]
    if (reviewer['enabled'] is not False or reviewer['mayAuthorizeNominalSimulation'] is not False
            or reviewer['qualificationOnly'] is not False or reviewer['allowQualificationFixture'] is not False
            or reviewer['reviewClass'] != body['reviewClass']):
        raise ValueError('Exact disabled author/owner policy required')
    public=Path(reviewer['publicKeyFile'])
    if not public.is_absolute():public=REPO/public
    if sha(public.read_bytes()) != reviewer['publicKeyFileSHA256']:
        raise ValueError('Operator public-key binding differs')
    try:
        key=Path(private_key).expanduser().resolve(strict=True)
    except FileNotFoundError as error:
        raise ValueError('Signing key file not found; enter an existing absolute path or ~/path without surrounding quotes') from error
    if any((p/'.git').exists() for p in [key.parent,*key.parents]):
        raise ValueError('Signing key must remain outside source checkouts')
    if key.stat().st_uid != os.getuid() or key.stat().st_mode & 0o077:
        raise ValueError('Owner-private signing key permissions required')
    at=int(time.time()*1000) if now_ms is None else now_ms
    body.update(decisionId=str(uuid.uuid4()),decision='AUTHORIZE_EXACT_NOMINAL_SIMULATION_EXECUTION',
        competenceStatement=competence,issuedAtMs=at,expiresAtMs=at+lifetime_ms,
        parentReviews={name:'ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS'
                       for name in prepared['overlay']['pendingParentReviews']})
    reviewer.update(enabled=True,mayAuthorizeNominalSimulation=True,publicKeyFile=str(public.resolve()))
    # Leave terminal prompts visible; stdin must not double as passphrase input.
    with tempfile.TemporaryDirectory(prefix='ac01-owner-signing-') as directory:
        payload=Path(directory)/'payload.json'
        payload.write_bytes(canonical(body));payload.chmod(0o600)
        result=subprocess.run([str(openssl),'dgst','-sha384','-sign',str(key),str(payload)],
            stdout=subprocess.PIPE,check=True,timeout=60)
    envelope={'payload':body,'signature':base64.b64encode(result.stdout).decode()}
    verify_execution_review(prepared['contract'],prepared['overlay'],envelope,policy,
        openssl=openssl,now_ms=at,rehearsal=False)
    return envelope,policy


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared-command',type=Path,required=True)
    parser.add_argument('--sign',action='store_true')
    parser.add_argument('--enroll-author-owner-for-exact-nominal-execution',action='store_true')
    parser.add_argument('--private-key',type=Path)
    parser.add_argument('--competence-statement')
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    packet=json.loads((PACKETS/'ac01-current-execution-review-contract.json').read_text())
    api=runpy.run_path(str(REPO/'scripts/verify-ac01-prepared-contract.py'));api['verify'](packet)
    prepared=packet['preparedReviewContract'];command=private_json(args.prepared_command.expanduser())
    native=current_inputs(command,prepared)
    if not args.sign:
        if any((args.private_key,args.competence_statement,args.output_dir,
                args.enroll_author_owner_for_exact_nominal_execution)):
            parser.error('Signing inputs require explicit --sign')
        print(json.dumps({'result':'INPUTS_MATCH_NOT_AUTHORIZED','contractSHA256':prepared['contractSHA256'],
            'privateKeyAccessed':False,'executionAuthorized':False,'adapterCalls':0}));return 2
    if not (args.enroll_author_owner_for_exact_nominal_execution and args.private_key
            and args.competence_statement and args.output_dir):
        parser.error('Signing requires explicit enrollment, private-key path, competence/limits and fresh output directory')
    directory=args.output_dir.expanduser().absolute()
    if any((p/'.git').exists() for p in [directory.resolve(),*directory.resolve().parents]):
        raise ValueError('Private output must remain outside source checkouts')
    if directory.exists():raise ValueError('Fresh private output directory required')
    envelope,policy=signed_review(prepared,
        json.loads((PACKETS/'ac01-execution-decision.UNSIGNED.json').read_text()),
        json.loads((PACKETS/'ac01-execution-policy.DISABLED.json').read_text()),
        private_key=args.private_key,competence=args.competence_statement,openssl=native.openssl)
    # Refuse drift during operator signing, before publishing the authorization files.
    current_inputs(command,prepared)
    directory.mkdir(mode=0o700)
    decision=directory/'review-decision.json';trust=directory/'review-policy.json'
    write_new(decision,envelope);write_new(trust,policy)
    execution=list(command);i=execution.index('--prepare-review-contract');del execution[i:i+2]
    execution+=['--review-decision',str(decision),'--review-policy',str(trust)]
    write_new(directory/'execution-command.json',execution)
    print(json.dumps({'result':'SIGNED_REVIEW_VERIFIED_NOT_EXECUTED','contractSHA256':prepared['contractSHA256'],
        'caseAccepted':False,'domainAdmission':False,'adapterCalls':0}));return 0


if __name__=='__main__':raise SystemExit(main())
