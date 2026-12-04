"""TEST_ONLY follower transport, separate from the frozen voter implementation."""
import hashlib,json,socket,ssl,subprocess,threading,uuid
from pathlib import Path
from authority_bootstrap import AuthorityBootstrap
from projection_tls import profile_check
from observation_inbox import encode
from tls_native_worker import TlsNativeWorker,receive,send,canonical_group
from prepared_storage_adapter import source_snapshot
from pinned_package_fence import control_snapshot

class FollowerTlsWorker(TlsNativeWorker):
    def __init__(self,worker,grant,server,client,server_context,profile,directory,command,environment,*,control_fence=False):
        self._source_snapshot=control_snapshot if control_fence else source_snapshot
        self._source_pins=self._source_snapshot()
        profile_check(profile)
        if server_context.verify_mode!=ssl.CERT_REQUIRED:raise ValueError('Native owner listener requires client certificate verification')
        if worker not in {'go','rust'}:raise ValueError('Explicit supported native worker required')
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
        super().bind_owner(lambda:getattr(self,'_source_snapshot',source_snapshot)()==self._source_pins and validator())
