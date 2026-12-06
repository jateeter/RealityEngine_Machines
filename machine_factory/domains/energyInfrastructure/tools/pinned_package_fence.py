"""Pinned directory descriptors, fresh byte hashes; never metadata-only source approval."""
from concurrent.futures import ThreadPoolExecutor
import atexit
import errno
import resource
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import threading

ROOT=Path(__file__).resolve().parents[1]

class PinnedPackageFence:
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True);self._lock=threading.RLock();self._closed=False;self._invalid=False
        self._dirs={};self._links=[];self._handles={};self._reuse_descriptors=False
        self._pool=ThreadPoolExecutor(max_workers=4,thread_name_prefix="ei-source-bytes")
        try:
            self._dirs[()]=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            self._root_identity=self._identity(os.fstat(self._dirs[()]))
            raw=self._read((),'asset-manifest.json',4194304)
            self._manifest_sha=hashlib.sha256(raw).hexdigest();self._manifest_bytes=len(raw)
            document=json.loads(raw);self._entries=[];seen=set()
            for item in document['files']:
                name=item['path'];size=item['bytes'];sha=item['sha256']
                if not isinstance(name,str) or any(p in ('','.','..') for p in name.split('/')) or name=='asset-manifest.json' or name in seen:
                    raise ValueError('Unsafe or duplicate pinned package path')
                if type(size) is not int or not 0<=size<=134217728 or not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha):
                    raise ValueError('Invalid pinned package byte commitment')
                seen.add(name);parts=tuple(name.split('/'))
                for n in range(1,len(parts)):
                    key=parts[:n]
                    if key not in self._dirs:
                        parent=key[:-1];fd=os.open(key[-1],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=self._dirs[parent])
                        self._dirs[key]=fd;self._links.append((parent,key[-1],key,self._identity(os.fstat(fd))))
                self._entries.append((name,parts[:-1],parts[-1],size,sha))
            self._batches=[[] for _ in range(4)];weights=[0]*4
            for entry in sorted(self._entries,key=lambda e:e[3],reverse=True):
                index=min(range(4),key=lambda i:weights[i]);self._batches[index].append(entry);weights[index]+=entry[3]+32768
            self._pins={'asset-manifest.json':self._manifest_sha,**{name:sha for name,_,_,_,sha in self._entries}}
            limit=resource.getrlimit(resource.RLIMIT_NOFILE)[0]
            # Leave ample descriptors for native sockets/SQLite; never raise limits.
            self._reuse_descriptors=limit==resource.RLIM_INFINITY or limit>=len(self._entries)+1024
            self.snapshot()
        except BaseException:
            self.close();raise
    @staticmethod
    def _identity(info):return (info.st_dev,info.st_ino)
    def _read(self,directory,name,bound):
        key=(directory,name)
        retained=self._reuse_descriptors
        if retained and key in self._handles:
            fd,identity=self._handles[key]
        else:
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=self._dirs[directory])
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                os.close(fd);raise ValueError('Pinned package asset is not regular')
            identity=self._identity(info)
            if retained:self._handles[key]=(fd,identity)
        try:
            def check():
                info=os.stat(name,dir_fd=self._dirs[directory],follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):raise OSError(errno.ELOOP,'Pinned package leaf became a symlink')
                if not stat.S_ISREG(info.st_mode) or self._identity(info)!=identity:
                    raise ValueError('Pinned package leaf replaced')
                if info.st_size>bound:raise ValueError('Pinned package byte bound exceeded')
                return info.st_size
            size=check();data=os.pread(fd,bound+1,0)
            # Regular files can return short reads. Every call reads current bytes;
            # handles, never bytes or validation verdicts, are retained.
            while len(data)<size:
                chunk=os.pread(fd,size-len(data),len(data))
                if not chunk:break
                data+=chunk
            if check()!=size or len(data)!=size:raise ValueError('Pinned package asset changed during read')
            return data
        finally:
            if not retained:os.close(fd)
    def _verify_entry(self,entry):
        path,directory,name,size,sha=entry
        raw=self._read(directory,name,size)
        if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Pinned package asset bytes changed')

    def _verify_batch(self,entries):
        for entry in entries:self._verify_entry(entry)

    def _check_directories(self):
        if not stat.S_ISDIR(os.stat(self.root,follow_symlinks=False).st_mode) or self._identity(os.stat(self.root,follow_symlinks=False))!=self._root_identity:raise ValueError('Pinned package root replaced')
        for parent,name,key,identity in self._links:
            current=os.stat(name,dir_fd=self._dirs[parent],follow_symlinks=False)
            if not stat.S_ISDIR(current.st_mode) or self._identity(current)!=identity or self._identity(os.fstat(self._dirs[key]))!=identity:
                raise ValueError('Pinned package directory replaced')

    def snapshot(self,paths=None):
        with self._lock:
            if self._closed or self._invalid:raise ValueError('Pinned package fence closed or invalidated')
            try:
                self._check_directories()
                raw=self._read((),'asset-manifest.json',self._manifest_bytes)
                if len(raw)!=self._manifest_bytes or hashlib.sha256(raw).hexdigest()!=self._manifest_sha:raise ValueError('Pinned package manifest changed')
                selected=None if paths is None else set(paths)
                if selected is not None and not selected<=set(self._pins)-{'asset-manifest.json'}:raise ValueError('Unknown pinned source selection')
                if selected is None:
                    # Only byte reads/hashes run in workers. Authority and native
                    # callbacks remain on their owning thread and transaction.
                    for _ in self._pool.map(self._verify_batch,self._batches):pass
                else:
                    for entry in self._entries:
                        if entry[0] in selected:self._verify_entry(entry)
                self._check_directories()
                raw=self._read((),'asset-manifest.json',self._manifest_bytes)
                if len(raw)!=self._manifest_bytes or hashlib.sha256(raw).hexdigest()!=self._manifest_sha:raise ValueError('Pinned package manifest changed during check')
                return dict(self._pins) if selected is None else {name:sha for name,sha in self._pins.items() if name=='asset-manifest.json' or name in selected}
            except BaseException:
                self._invalid=True;raise
    def close(self):
        with self._lock:
            if self._closed:return
            self._closed=True
            self._pool.shutdown(wait=True,cancel_futures=True)
            for fd,_ in self._handles.values():os.close(fd)
            self._handles.clear()
            for fd in reversed(list(self._dirs.values())):os.close(fd)

_lock=threading.RLock()
_fence=None

def source_snapshot():
    global _fence
    with _lock:
        if _fence is None:
            _fence=PinnedPackageFence(ROOT);atexit.register(_fence.close)
        return _fence.snapshot()


def control_snapshot():
    """Native control inputs per owner; whole package remains fenced at role/commit.

    This is an additional RPC fence, not a replacement for the full-package
    comparisons surrounding every five-member call. Test/build/report tools are
    checked there, without repeatedly reading them inside native owner callbacks.
    """
    global _fence
    with _lock:
        if _fence is None:
            _fence=PinnedPackageFence(ROOT);atexit.register(_fence.close)
        from authenticated_observation_ingress import PINS
        selected=set(PINS)|{
            'tools/pinned_package_fence.py', 'tools/follower_tls_worker.py',
            'tools/role_separated_native.py', 'tools/role_failure_revocation.py',
            'tools/projection_tls.py', 'tools/follower_worker/worker.rs',
            'tools/follower_worker/worker.go', 'tools/follower_gate/gate.rs',
            'tools/follower_gate/gate.go', 'tools/follower_gate/access.rs',
            'tools/follower_gate/access.go', 'tools/scoped_simulation_command.py',
            'tools/prepared_storage_adapter.py', 'tools/fenced_storage_adapter.py',
            'tools/protected_storage_adapter.py', 'tools/command_intent_store.py',
            'tools/durable_storage.py', 'tools/durable_protection.py',
            'tools/independent_protection.py', 'tools/signed_protection_source.py',
            'tools/protection_tls_peer.py', 'tools/simulator_evidence.py',
            'tools/observation_inbox.py', 'tools/sunspec_tls_peer.py',
            'assets/generic-protection-profile.json','tools/ac01_dispatch.py',
            'assets/ac01-dispatch-scenario.json','tools/ac01_utility_source.py',
            'tools/utility_tls_peer.py','candidate-machines/ENI_EXT_ObservationQualification.json',
            'tools/durable_ramp_simulator.mjs','tools/simulate_ac01_ramp.mjs',
            'tools/ac01_dynamic.py','tools/ac01_ramp.py','assets/ac01-ramp-profile.json',
            'tools/electrical_network.mjs','tools/ac01_electrical.py','assets/ac01-electrical-profile.json',
            'tools/operating_service.py','assets/ac01-operating-service.json',
            'tools/build_coupled_observation_oracle.py','assets/coupled-observation-oracle.json'}
        return _fence.snapshot(selected)
