"""TEST_ONLY bounded pinned-mTLS native worker; live owner RPC, no stdio frames."""
import hashlib
import json
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import threading
import uuid
from authority_bootstrap import AuthorityBootstrap
from observation_inbox import encode
from projection_tls import profile_check
from native_observation_fanout import RequiredNativeFanout
from sunspec_tls_peer import exact

BOUND=65536


def canonical_group(name, profile):
    t=profile['tls']['keyExchangeGroups']
    allowed={group.casefold():group for group in t['preferred']+t['fallback']}
    if not isinstance(name,str) or name.casefold() not in allowed:raise ValueError('Native worker group outside profile')
    return allowed[name.casefold()]


def send(stream,value):
    body=encode(value).encode()
    if not 2<=len(body)<=BOUND:raise ValueError('Native worker request bound exceeded')
    stream.sendall(struct.pack('>I',len(body))+body)


def receive(stream):
    length=struct.unpack('>I',exact(stream,4))[0]
    if not 2<=length<=BOUND:raise ValueError('Native worker frame bound exceeded')
    return json.loads(exact(stream,length))


class TlsNativeWorker:
    def __init__(self,worker,grant,server,client,server_context,profile,directory,command,environment):
        profile_check(profile)
        if server_context.verify_mode!=ssl.CERT_REQUIRED:raise ValueError('Native owner listener requires client certificate verification')
        if worker not in {'lsp','scala'}:raise ValueError('Explicit supported native worker required')
        self.epoch,self.revision,self.lease_ms=grant.epoch,grant.revision(),grant.lease_ms
        self._lock=threading.RLock();self._owner=None;self._sequence=0;self._socket=None;self._process=None;self._closed=False
        directory=Path(directory);AuthorityBootstrap._directory(directory.parent);directory.mkdir(mode=0o700,exist_ok=False)
        self.directory=directory;token=uuid.uuid4().hex
        pin=lambda p:hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(p).read_text())).hexdigest()
        listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(30)
        cfg={'worker':worker,'port':listener.getsockname()[1],'token':token,'serverPin':pin(server['cert']),
             'epoch':self.epoch,'revision':self.revision,'leaseMs':self.lease_ms,'profile':profile,
             'candidate':str(Path(__file__).resolve().parents[1]/'candidate-machines/ENI_EXT_ObservationQualification.json'),
             'emptyCorpus':str(directory/'empty'),'material':{k:str(v) if v is not None else None for k,v in client.items()}}
        (directory/'empty').mkdir();config=directory/'config.json';config.write_text(encode(cfg));config.chmod(0o600)
        self._log=(directory/'worker.log').open('w')
        try:
            self._process=subprocess.Popen([*command,str(config)],env=environment,stdin=subprocess.DEVNULL,stdout=self._log,stderr=subprocess.STDOUT)
            raw,_=listener.accept();raw.settimeout(8);raw.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            try:self._socket=server_context.wrap_socket(raw,server_side=True)
            except BaseException:raw.close();raise
            peer=self._socket
            t=profile['tls'];groups=t['keyExchangeGroups']['preferred']+t['keyExchangeGroups']['fallback']
            diagnostics={'clientPinMatches':hashlib.sha256(peer.getpeercert(binary_form=True)).hexdigest()==pin(client['cert']),'version':peer.version(),'cipher':peer.cipher()[0],'group':peer.group()}
            metadata=directory/'peer-diagnostics.json';metadata.write_text(encode(diagnostics));metadata.chmod(0o600)
            if not diagnostics['clientPinMatches'] or peer.version()!='TLSv1.3' or peer.cipher()[0] not in t['cipherSuites'] :raise ValueError('Native worker peer/profile mismatch')
            self.transport={'version':peer.version(),'cipher':peer.cipher()[0],'group':canonical_group(peer.group(),profile),'mtls':True,'worker':worker}
            hello=receive(peer)
            if hello!={'kind':'HELLO','worker':worker,'token':token,'epoch':self.epoch,'revision':self.revision,'leaseMs':self.lease_ms}:raise ValueError('Native worker session/scope mismatch')
            send(peer,{'kind':'READY'})
        except BaseException:
            self.close();raise
        finally:listener.close()

    def bind_owner(self,validator):
        with self._lock:
            if self._owner is not None or self._closed or not callable(validator):raise ValueError('Native worker owner binding refused')
            self._owner=validator

    def _exchange_impl(self,kind,**fields):
        with self._lock:
            if self._closed or self._socket is None:raise ValueError('Native worker closed')
            self._sequence+=1;sequence=self._sequence;checks=0;denied=False
            send(self._socket,{'kind':kind,'id':sequence,**fields})
            for _ in range(10):
                msg=receive(self._socket)
                if msg.get('id')!=sequence:raise ValueError('Native worker response sequence mismatch')
                if msg.get('kind')=='OWNER_CHECK':
                    if kind not in {'DELIVER','ATTEMPT'} or set(msg)!={'kind','id','check'} or type(msg['check']) is not int or msg['check']!=checks+1 or checks>=8:raise ValueError('Invalid native owner check')
                    checks+=1
                    try:active=bool(self._owner is not None and self._owner())
                    except BaseException:active=False
                    denied=denied or not active
                    send(self._socket,{'kind':'OWNER_VERDICT','id':sequence,'check':checks,'active':active})
                elif msg.get('kind')=='RESULT' and set(msg)=={'kind','id','result'}:
                    result=RequiredNativeFanout.validate(msg['result'])
                    if result['simulationInvoked'] and (checks<2 or denied):raise ValueError('Native worker simulation lacked live owner checks')
                    return result
                else:raise ValueError('Invalid native worker message')
            raise ValueError('Native worker owner-check bound exceeded')

    def _exchange(self,kind,**fields):
        with self._lock:
            try:return self._exchange_impl(kind,**fields)
            except BaseException:
                self.close()
                raise

    def deliver(self,vector,observed_ms,uncertainty_ms,max_age_ms):
        if self._owner is None:raise ValueError('Native worker owner not bound')
        return self._exchange('DELIVER',frame=vector,observedAtMs=observed_ms,uncertaintyMs=uncertainty_ms,maxAgeMs=max_age_ms)
    def attempt_simulation(self):return self._exchange('ATTEMPT')
    def revoke(self):
        if not self._closed and self._socket is not None:
            try:self._exchange('REVOKE')
            except BaseException:self.close()
    def close(self):
        with self._lock:
            if self._closed:return
            self._closed=True
            if self._socket is not None:
                try:self._socket.shutdown(socket.SHUT_RDWR)
                except OSError:pass
                self._socket.close()
            if self._process is not None and self._process.poll() is None:
                self._process.terminate()
                try:self._process.wait(timeout=5)
                except subprocess.TimeoutExpired:self._process.kill();self._process.wait(timeout=5)
            if hasattr(self,'_log'):self._log.close()
