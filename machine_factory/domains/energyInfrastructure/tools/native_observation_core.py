"""Fresh-build native C ABI, owned and synchronized in the authenticated process."""
from contextlib import contextmanager
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import threading
from observation_inbox import ROOT
from run_cpp_observation_candidate import output, source_inventory

OWNER_VALID = ctypes.CFUNCTYPE(ctypes.c_int)

class NativeObservationCore:
    def __init__(self, library, grant, *, operating_service=False):
        self._lib = library
        self._lock = threading.RLock()
        self._owner_callback = None
        self.epoch, self.revision, self.lease_ms = grant.epoch, grant.revision(), grant.lease_ms
        library.energy_core_create.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_long]
        library.energy_core_create.restype=ctypes.c_void_p
        library.energy_core_deliver.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_double),ctypes.c_int,ctypes.c_longlong,ctypes.c_long,ctypes.c_long,OWNER_VALID]
        library.energy_core_deliver.restype=ctypes.c_char_p
        library.energy_core_attempt.argtypes=[ctypes.c_void_p,OWNER_VALID];library.energy_core_attempt.restype=ctypes.c_char_p
        library.energy_core_revoke.argtypes=[ctypes.c_void_p];library.energy_core_revoke.restype=None
        library.energy_core_destroy.argtypes=[ctypes.c_void_p];library.energy_core_destroy.restype=None
        create=library.energy_core_create_service if operating_service else library.energy_core_create
        create.argtypes=library.energy_core_create.argtypes;create.restype=ctypes.c_void_p
        library.energy_core_source_state.argtypes=[ctypes.c_void_p,ctypes.c_int];library.energy_core_source_state.restype=ctypes.c_char_p
        self._handle=create(str(ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json').encode(),self.epoch.encode(),self.revision.encode(),self.lease_ms)
        if not self._handle:raise ValueError('Native core initialization failed')
    def bind_owner(self,validator):
        with self._lock:
            self._open()
            if self._owner_callback is not None:raise ValueError('Native owner already bound')
            def checked():
                try:return 1 if validator() else 0
                except BaseException:return 0
            self._owner_callback=OWNER_VALID(checked)
    def _result(self,raw):
        if not raw or len(raw)>4096:raise ValueError('Invalid native result')
        result=json.loads(raw)
        if result['controlAction']!='DENY' or result['acceptedDomainSourceActivationPerformed'] is not False or result['behavioralCasesRun']!=0:raise ValueError('Native result claimed authority')
        return result
    def _open(self):
        if not self._handle:raise ValueError('Native core is closed')
    def deliver(self,vector,observed_ms,uncertainty_ms,max_age_ms):
        with self._lock:
            self._open()
            if self._owner_callback is None:raise ValueError('Native owner not bound')
            if len(vector)!=32:raise ValueError('Native vector width mismatch')
            return self._result(self._lib.energy_core_deliver(self._handle,(ctypes.c_double*32)(*vector),32,observed_ms,uncertainty_ms,max_age_ms,self._owner_callback))
    def attempt_simulation(self):
        with self._lock:
            self._open()
            if self._owner_callback is None:raise ValueError('Native owner not bound')
            return self._result(self._lib.energy_core_attempt(self._handle,self._owner_callback))
    def revoke(self):
        with self._lock:
            if self._handle:self._lib.energy_core_revoke(self._handle)
    def source_state(self, *, retire=False):
        with self._lock:
            self._open()
            return self._result(self._lib.energy_core_source_state(self._handle,int(retire)))
    def close(self):
        with self._lock:
            if self._handle:self._lib.energy_core_destroy(self._handle);self._handle=None;self._owner_callback=None

@contextmanager
def build_native_library(cpp_root):
    from verify_observation_candidate import verify
    verify(ROOT)
    cpp_root=Path(cpp_root).resolve();sources=source_inventory((cpp_root/'Makefile').read_text())
    helper=ROOT/'tools/native_observation_core.cpp';gate=ROOT/'tools/observation_validity_gate.hpp'
    def manifest():
        files=[cpp_root/'Makefile',*(cpp_root/p for p in sources),*sorted((cpp_root/'include').rglob('*.hpp'))]
        return {str(p.relative_to(cpp_root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    before=manifest();commit=output(['git','-C',str(cpp_root),'rev-parse','HEAD'])
    pins={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [helper,gate,ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json']}
    with tempfile.TemporaryDirectory(prefix='energy-native-ingress-') as td:
        library=Path(td)/'observation.dylib';boost=output(['brew','--prefix','boost']);openssl=output(['brew','--prefix','openssl@3']);sdk=output(['xcrun','--show-sdk-path'])
        cmd=['c++','-std=c++20','-O0','-dynamiclib','-fPIC','-I'+str(cpp_root/'include'),'-I'+boost+'/include','-I'+openssl+'/include','-isysroot',sdk,'-isystem',sdk+'/usr/include/c++/v1',*(str(cpp_root/p) for p in sources),str(helper),'-pthread','-L'+openssl+'/lib','-lssl','-lcrypto','-o',str(library)]
        built=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
        if built.returncode:raise ValueError('Native ingress build failed: '+built.stderr[-4000:])
        if manifest()!=before or output(['git','-C',str(cpp_root),'rev-parse','HEAD'])!=commit or any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha for p,sha in pins.items()):raise ValueError('Source changed during native ingress build')
        loaded=ctypes.CDLL(str(library))
        try:
            yield loaded,{'cppCommit':commit,'cppWorktreeDirty':bool(output(['git','-C',str(cpp_root),'status','--porcelain'])),'sourceManifestSHA256':hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),'ownedPins':pins,'librarySHA256':hashlib.sha256(library.read_bytes()).hexdigest()}
        finally:
            if manifest()!=before or output(['git','-C',str(cpp_root),'rev-parse','HEAD'])!=commit or any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha for p,sha in pins.items()):raise ValueError('Native ingress sources changed during execution')
