"""Detached TEST_ONLY simulator statements; no Modbus metadata extension or physical truth."""
import base64
import hashlib
import json
from pathlib import Path
import ssl
import subprocess
import tempfile

FIELDS={'schemaVersion','kind','configurationSHA256','serverCertificateSHA256','epoch','sequence','observedAt','quality','clockUncertaintyMs','clockAuthority','calibrationRevision','blockSHA256'}
def encoded(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def command(args):
    result=subprocess.run(['openssl',*args],capture_output=True,timeout=10)
    if result.returncode:raise ValueError('Simulator signature operation failed')
    return result.stdout

def sign(statement,key_path):
    """Trusted test-simulator authority only; never called by the observation consumer."""
    with tempfile.TemporaryDirectory(prefix='energy-simulator-sign-') as td:
        body=Path(td)/'statement';body.write_bytes(encoded(statement))
        signature=command(['dgst','-sha384','-sign',str(key_path),str(body)])
    return {'statement':statement,'signature':base64.b64encode(signature).decode('ascii')}

def verify(evidence,certificate,config,config_sha,block_hex,acquired_at,evaluation,last_sequence,last_observed):
    from observation_inbox import milliseconds
    if not isinstance(evidence,dict) or set(evidence)!={'statement','signature'} or len(encoded(evidence))>16384:raise ValueError('Invalid simulator evidence envelope')
    s=evidence['statement']
    if not isinstance(s,dict) or set(s)!=FIELDS:raise ValueError('Invalid simulator statement fields')
    if (s['schemaVersion']!='1.0.0' or s['kind']!='SIGNED_TEST_ONLY_SIMULATOR_SAMPLE' or s['configurationSHA256']!=config_sha or s['serverCertificateSHA256']!=config['serverCertificateSHA256'] or s['epoch']!=config['simulatorEpoch']
        or s['clockAuthority']!='SIMULATED_CLOCK' or s['calibrationRevision']!='GENERIC_SIMULATED_CALIBRATION_V1' or s['blockSHA256']!=hashlib.sha256(bytes.fromhex(block_hex)).hexdigest()):raise ValueError('Simulator statement identity/configuration mismatch')
    if type(s['sequence']) is not int or not 1<=s['sequence']<=2**53-1 or s['sequence']!=last_sequence+1:raise ValueError('Replayed, reset or out-of-order simulator sequence')
    if s['quality'] not in ['GOOD','BAD','UNKNOWN'] or type(s['clockUncertaintyMs']) is not int or not 0<=s['clockUncertaintyMs']<=100:raise ValueError('Unsupported simulator quality/clock evidence')
    observed=milliseconds(s['observedAt']);acquired=milliseconds(acquired_at);evaluated=milliseconds(evaluation)
    if observed>acquired or acquired>evaluated or evaluated-observed+s['clockUncertaintyMs']>config['maxAgeMs'] or (last_observed is not None and observed<=milliseconds(last_observed)):raise ValueError('Simulator clock is future, stale or reordered')
    if not isinstance(certificate,str) or len(certificate)>8192 or certificate.count('-----BEGIN CERTIFICATE-----')!=1:raise ValueError('Expected one bounded peer certificate')
    try:der=ssl.PEM_cert_to_DER_cert(certificate);signature=base64.b64decode(evidence['signature'],validate=True)
    except (ValueError,TypeError) as e:raise ValueError('Malformed simulator certificate/signature') from e
    if hashlib.sha256(der).hexdigest()!=config['serverCertificateSHA256'] or not 1<=len(signature)<=512:raise ValueError('Simulator certificate/signature binding mismatch')
    with tempfile.TemporaryDirectory(prefix='energy-simulator-verify-') as td:
        root=Path(td);(root/'cert').write_text(certificate);(root/'body').write_bytes(encoded(s));(root/'sig').write_bytes(signature)
        public=command(['x509','-in',str(root/'cert'),'-pubkey','-noout']);(root/'pub').write_bytes(public)
        command(['dgst','-sha384','-verify',str(root/'pub'),'-signature',str(root/'sig'),str(root/'body')])
    return s
