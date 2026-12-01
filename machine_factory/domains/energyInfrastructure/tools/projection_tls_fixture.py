"""Named local unit fixture CA only; live probes use the CI PKI issuer."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
from simulator_evidence import command
from projection_tls import session

_MATERIAL=None

def material():
    global _MATERIAL
    if _MATERIAL is None:
        tmp=tempfile.TemporaryDirectory(prefix='TEST_ONLY_projection_ca_');root=Path(tmp.name)
        ca=root/'ca.pem';key=root/'ca.key'
        command(['genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(key)])
        command(['req','-new','-x509','-key',str(key),'-sha384','-days','1','-subj','/CN=TEST_ONLY_PROJECTION_CA','-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign','-out',str(ca)])
        result=[]
        for i,role in enumerate(['server','client'],1):
            k=root/(role+'.key');csr=root/(role+'.csr');cert=root/(role+'.pem');ext=root/(role+'.ext')
            command(['genpkey','-algorithm','EC','-pkeyopt','ec_paramgen_curve:secp384r1','-out',str(k)])
            command(['req','-new','-key',str(k),'-subj','/CN=TEST_ONLY_PROJECTION_'+role,'-out',str(csr)])
            ext.write_text('subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage='+role+'Auth\n'+('subjectAltName=IP:127.0.0.1\n' if role=='server' else ''))
            command(['x509','-req','-in',str(csr),'-CA',str(ca),'-CAkey',str(key),'-set_serial',str(i),'-days','1','-sha384','-extfile',str(ext),'-out',str(cert)])
            result.append({'cert':cert,'key':k,'ca':ca,'crl':None})
        _MATERIAL=(tmp,*result)
    return _MATERIAL[1:]

PROFILE={'profileId':'TEST_ONLY_UNIT_PROFILE_NOT_INSTALL_AUTHORITY','tls':{'versions':['TLSv1.3'],'cipherSuites':['TLS_AES_256_GCM_SHA384','TLS_CHACHA20_POLY1305_SHA256'],'keyExchangeGroups':{'preferred':['X25519MLKEM768'],'fallback':['X25519','secp384r1']}}}
@contextmanager
def fixture():
    server,client=material()
    with session(server,client,PROFILE) as s:yield s
