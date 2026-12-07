"""Fail-closed specialist capability certification gate.

This is an organizational signed-envelope profile, not a W3C VC proof suite or
an accreditation service. Issuer trust and accreditation are owner-configured.
A signature authenticates an assertion; independent assessment remains the
issuer's responsibility. Test credentials cannot certify a release.
"""
import base64
import hashlib
from pathlib import Path
import subprocess
import tempfile
from specialist_behaviors import canonical,digest

CHECKS={'representation','identity','liveCapability','wireInteroperability','authorizationBoundary','recoveryReadback'}


def verify_envelope(envelope,key,openssl):
    if not isinstance(envelope,dict) or set(envelope)!={'payload','signature'}:raise ValueError('Exact signed envelope required')
    raw=canonical(envelope['payload'])
    if len(raw)>65536:raise ValueError('Bounded certificate/status required')
    try:signature=base64.b64decode(envelope['signature'],validate=True)
    except (ValueError,TypeError):raise ValueError('Invalid signature encoding')
    if not 1<=len(signature)<=8192:raise ValueError('Bounded signature required')
    with tempfile.TemporaryDirectory(prefix='ei-certification-') as directory:
        root=Path(directory);(root/'payload').write_bytes(raw);(root/'signature').write_bytes(signature)
        result=subprocess.run([str(openssl),'dgst','-sha384','-verify',str(key),'-signature',str(root/'signature'),str(root/'payload')],capture_output=True,timeout=10)
        if result.returncode:raise ValueError('Unverified issuer signature')
    return envelope['payload']


def verify_certificate(certificate,status,policy,expected,evidence_root,*,now_ms,openssl):
    if type(now_ms) is not int or now_ms<0:raise ValueError('Explicit verifier time required')
    required={'certificateId','issuer','subject','scheme','assuranceClass','scopeSHA256','capabilitySHA256','representationSHA256','issuedAtMs','expiresAtMs','assessment','evidence'}
    body=certificate.get('payload',{})
    if not isinstance(body,dict) or set(body)!=required:raise ValueError('Exact capability certificate required')
    issuer=policy['issuers'].get(body['issuer'])
    if not issuer or issuer.get('enabled') is not True:raise ValueError('Issuer is not an approved certification authority')
    key=Path(issuer['publicKeyFile']).resolve(strict=True)
    if hashlib.sha256(key.read_bytes()).hexdigest()!=issuer['publicKeyFileSHA256']:raise ValueError('Issuer trust key changed')
    body=verify_envelope(certificate,key,openssl)
    if body['assuranceClass']=='SYNTHETIC_TEST' or body['assuranceClass'] not in policy['acceptedAssuranceClasses']:raise ValueError('Certification assurance class is not accepted for release')
    if body['scheme'] not in issuer['schemes']:raise ValueError('Issuer not trusted for this certification scheme')
    if (policy.get('requireExternalAccreditation') is True
            and body['scheme'] not in issuer.get('independentlyApprovedAccreditedSchemes',[])):
        raise ValueError('External accreditation for this scheme not established in owner trust policy')
    if body['issuer']==body['subject'] or body['assessment']['reviewerPrincipal']==body['subject']:raise ValueError('Self certification is not accepted')
    if any(body[name]!=expected[name] for name in ('subject','scopeSHA256','capabilitySHA256','representationSHA256')):raise ValueError('Certified identity/scope/build differs from target')
    if any(type(body[name]) is not int for name in ('issuedAtMs','expiresAtMs')) or not body['issuedAtMs']<=now_ms<body['expiresAtMs']:raise ValueError('Certificate expired or not yet valid')
    assessment=body['assessment']
    if (set(assessment)!={'reviewerPrincipal','checks'} or set(assessment['checks'])!=CHECKS
            or any(value!='PASS' for value in assessment['checks'].values())):raise ValueError('Required independent capability qualification is incomplete')
    state=verify_envelope(status,key,openssl)
    if (set(state)!={'certificateId','certificateSHA256','status','issuedAtMs','expiresAtMs'}
            or state['certificateId']!=body['certificateId'] or state['certificateSHA256']!=digest(body)
            or state['status']!='GOOD' or any(type(state[n]) is not int for n in ('issuedAtMs','expiresAtMs'))
            or not state['issuedAtMs']<=now_ms<state['expiresAtMs']
            or state['expiresAtMs']-state['issuedAtMs']>policy['maxStatusAgeMs']):raise ValueError('Fresh signed non-revoked certificate status required')
    root=Path(evidence_root).resolve(strict=True)
    if not isinstance(body['evidence'],list) or not 1<=len(body['evidence'])<=64:raise ValueError('Assessment evidence required')
    seen=set()
    for artifact in body['evidence']:
        if not isinstance(artifact,dict) or set(artifact)!={'path','sha256'} or artifact['path'] in seen:raise ValueError('Unique exact evidence references required')
        path=(root/artifact['path']).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size>16777216:raise ValueError('Evidence outside scoped assessment package')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=artifact['sha256']:raise ValueError('Assessment evidence changed')
        seen.add(artifact['path'])
    return {'status':'CERTIFIED_FOR_EXACT_SCOPE','certificateId':body['certificateId'],'certificateSHA256':digest(body),
            'issuer':body['issuer'],'subject':body['subject'],'scheme':body['scheme'],
            'actuationAuthorized':False,'domainAdmission':False}


def completion_status(certificate,status,policy,expected,evidence_root,*,now_ms,openssl):
    """Release-facing gate. Absent certification is an incomplete disposition."""
    if policy.get('requiredForCompletion') is not True:raise ValueError('Owner-required certification policy missing')
    if certificate is None or status is None:
        return {'complete':False,'status':'INCOMPLETE_CERTIFICATION_NOT_ISSUED','domainAdmission':False}
    result=verify_certificate(certificate,status,policy,expected,evidence_root,now_ms=now_ms,openssl=openssl)
    return {'complete':True,'status':'SPECIALIST_CERTIFICATION_GATE_PASSED','certification':result,'domainAdmission':False}


def load_policy(path):
    """Resolve public-key references relative to the approved policy file."""
    import json
    path=Path(path).resolve(strict=True)
    if path.stat().st_size>1048576:raise ValueError('Bounded issuer policy required')
    policy=json.loads(path.read_text())
    for issuer in policy['issuers'].values():
        key=Path(issuer['publicKeyFile'])
        if not key.is_absolute():key=path.parent/key
        issuer['publicKeyFile']=str(key.resolve(strict=True))
    return policy


def main():
    import argparse
    import json
    import shutil
    import time
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy',type=Path,required=True,help='Operator-approved issuer trust policy, not certificate-supplied trust')
    parser.add_argument('--expected',type=Path,help='Trusted current subject/scope/capability/representation hashes')
    parser.add_argument('--certificate',type=Path)
    parser.add_argument('--status',type=Path)
    parser.add_argument('--evidence-root',type=Path)
    parser.add_argument('--openssl',type=Path)
    args=parser.parse_args()
    def read(path):
        if path.stat().st_size>1048576:raise ValueError('Bounded certification input required')
        return json.loads(path.read_text())
    try:
        policy=load_policy(args.policy)
        if args.certificate is None and args.status is None:
            result=completion_status(None,None,policy,{},Path('.'),now_ms=int(time.time()*1000),openssl='not-invoked')
        else:
            if any(value is None for value in (args.certificate,args.status,args.expected,args.evidence_root)):
                raise ValueError('Certificate, signed status, trusted target hashes and scoped evidence must be supplied together')
            openssl=args.openssl or shutil.which('openssl')
            if not openssl:raise ValueError('Existing OpenSSL verifier unavailable')
            result=completion_status(read(args.certificate),read(args.status),policy,read(args.expected),args.evidence_root,
                                     now_ms=int(time.time()*1000),openssl=openssl)
        print(json.dumps(result,indent=2));return 0 if result['complete'] else 2
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        # Preserve source files for independent inspection; do not expose keys,
        # credentials or arbitrary model-controlled content in the error output.
        print(json.dumps({'complete':False,'status':'INVALID_OR_UNVERIFIED_CERTIFICATION','domainAdmission':False},indent=2));return 1


if __name__=='__main__':raise SystemExit(main())
