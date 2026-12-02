#!/usr/bin/env python3
"""TEST_ONLY real native delivery crash boundaries; no automatic replay of uncertainty."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import WriterGrant, AuthenticatedObservationIngress
from native_observation_core import NativeObservationCore, build_native_library
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from simulator_evidence import sign
from writer_authority import WriterAuthority
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair


def child(bundle_path):
    b=json.loads(bundle_path.read_text())
    store=ObservationInbox(b['directory'],b['config'])
    boot=AuthorityBootstrap(b['bootstrap'],b['bootstrapPin'],b['authority'])
    grant=WriterGrant.issue_test_only(store,boot.scoped_ingress(WriterGrant.scope_for(store)),lease_ms=1000)
    core=NativeObservationCore(ctypes.CDLL(b['library']),grant)
    bridge=AuthenticatedObservationIngress(store,grant,core)
    callbacks=0
    def pause():
        path=Path(b['ready']);tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps({'checkpoint':b['checkpoint'],'nativeCallbacks':callbacks}));tmp.chmod(0o600);tmp.replace(path)
        while True:time.sleep(1)
    begin,consume,deliver,ack=store.begin_native_delivery,store.consume_simulated,core.deliver,store.acknowledge_native_delivery
    def intent(*a):
        result=begin(*a)
        if b['checkpoint']=='after-intent':pause()
        return result
    def consumed(*a):
        result=consume(*a)
        if b['checkpoint']=='after-consumption':pause()
        return result
    def native(*a):
        nonlocal callbacks
        result=deliver(*a);callbacks=result['simulationCallbacks']
        if b['checkpoint']=='after-native':pause()
        return result
    def acknowledged(*a):
        result=ack(*a)
        if b['checkpoint']=='after-acknowledgement':pause()
        return result
    store.begin_native_delivery=intent;store.consume_simulated=consumed;core.deliver=native;store.acknowledge_native_delivery=acknowledged
    bridge.deliver(1,b['evidence'],b['certificate'])
    raise ValueError('Native crash checkpoint missed')


def run(cpp_root,ci_root,localai_root):
    pki=module('delivery_pki',ci_root/'scripts/lib/re_pki.py')
    tls=module('delivery_tls',localai_root/'services/api/core/lane_tls.py')
    block=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    profile=json.loads((ci_root/'config/transport-profile.json').read_text())
    with tempfile.TemporaryDirectory(prefix='energy-native-recovery-') as td,environment({'RE_PKI_DIR':str(Path(td)/'pki'),'INSTANCE_CLOCK_DIR':str(Path(td)/'clocks')}),build_native_library(cpp_root) as (library,provenance):
        root=Path(td);pki.init()
        for name,role,ips in [('meter','server',['127.0.0.1']),('worker','server',['127.0.0.1']),('collector','client',[])]:pki.issue(name,role,[],ips,None)
        meter,worker,collector=[pki.paths(n) for n in ['meter','worker','collector']]
        server,client=context(tls,meter,True),context(tls,collector)
        sp,cp=pin(meter['cert']),pin(collector['cert']);certificate=Path(meter['cert']).read_text()
        def acquire(store):
            observed=now();r,s,e,se=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
            if e or se or not s['readServed'] or s['writeApplied']:raise ValueError('Native recovery acquisition failed')
            statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':store.config['simulatorEpoch'],'sequence':r['sequence'],'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
            return sign(statement,meter['key'])
        with session(worker,collector,profile) as projection:
            cases=[]
            for checkpoint in ['after-intent','after-consumption','after-native','after-acknowledgement']:
                cfg=configuration(sp,60000,simulator_epoch=checkpoint)
                store=ObservationInbox.create(root/(checkpoint+'-inbox'),cfg)
                policy=WriterAuthority.create_test_only(root/(checkpoint+'-authority'))
                boot_path=root/(checkpoint+'-bootstrap.json');boot_pin=AuthorityBootstrap.provision_test_only(boot_path,policy)
                boot=AuthorityBootstrap(boot_path,boot_pin,policy.path.parent)
                enrollment=boot.admin().enroll_test_only(WriterGrant.scope_for(store));evidence=acquire(store)
                ready=root/(checkpoint+'.ready');bundle=root/(checkpoint+'.json')
                bundle.write_text(json.dumps({'directory':str(store.path.parent),'config':cfg,'bootstrap':str(boot_path),'bootstrapPin':boot_pin,'authority':str(policy.path.parent),'library':library._name,'ready':str(ready),'checkpoint':checkpoint,'evidence':evidence,'certificate':certificate}));bundle.chmod(0o600)
                process=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--test-only','--child',str(bundle)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    deadline=time.monotonic()+20
                    while not ready.exists():
                        if process.poll() is not None or time.monotonic()>=deadline:raise ValueError('Native child failed before checkpoint: '+checkpoint)
                        time.sleep(.02)
                    observed=json.loads(ready.read_text())
                    expected_callbacks=int(checkpoint in ['after-native','after-acknowledgement'])
                    if observed!={'checkpoint':checkpoint,'nativeCallbacks':expected_callbacks}:raise ValueError('Native callback checkpoint mismatch')
                    process.kill();process.wait(timeout=5)
                    if process.returncode!=-signal.SIGKILL:raise ValueError('Native owner did not die by SIGKILL')
                finally:
                    if process.poll() is None:process.kill();process.wait(timeout=5)
                reopened=ObservationInbox(store.path.parent,cfg)
                acknowledged=checkpoint=='after-acknowledgement'
                if reopened.inspect()['consumed']!=int(checkpoint!='after-intent') or reopened.native_deliveries()[0]['status']!=('ACKNOWLEDGED' if acknowledged else 'PENDING'):raise ValueError('Native durable state mismatch')
                grant=WriterGrant.issue_test_only(reopened,boot.scoped_ingress(WriterGrant.scope_for(reopened)),lease_ms=1000)
                restarted=NativeObservationCore(library,grant)
                try:
                    if acknowledged:
                        bridge=AuthenticatedObservationIngress(reopened,grant,restarted)
                        denied=restarted.attempt_simulation()
                        if denied['simulationInvoked'] or denied['simulationCallbacks']!=0:raise ValueError('Restart restored native lease')
                        try:bridge.deliver(1,evidence,certificate)
                        except ValueError:pass
                        else:raise ValueError('Acknowledged receipt replayed')
                    else:
                        try:AuthenticatedObservationIngress(reopened,grant,restarted)
                        except ValueError:pass
                        else:raise ValueError('Uncertain native outcome resumed')
                    if policy.is_active(enrollment,WriterGrant.scope_for(reopened)):raise ValueError('Failed recovery left enrollment active')
                finally:restarted.close()
                # Explicit fresh scope; neither old receipt nor process-local lease is reused.
                fresh=ObservationInbox.create(root/(checkpoint+'-fresh'),configuration(sp,60000,simulator_epoch=checkpoint+'.fresh'))
                scope=WriterGrant.scope_for(fresh);boot.admin().enroll_test_only(scope)
                fresh_grant=WriterGrant.issue_test_only(fresh,boot.scoped_ingress(scope),lease_ms=1000)
                fresh_core=NativeObservationCore(library,fresh_grant)
                try:
                    bridge=AuthenticatedObservationIngress(fresh,fresh_grant,fresh_core)
                    result=bridge.deliver(1,acquire(fresh),certificate)
                    if not result['nativeResult']['simulationInvoked'] or result['nativeResult']['simulationCallbacks']!=1 or fresh.native_deliveries()[0]['status']!='ACKNOWLEDGED':raise ValueError('Fresh native requalification failed')
                finally:fresh_core.close()
                cases.append({'checkpoint':checkpoint,'signal':'SIGKILL','callbacksBeforeCrash':expected_callbacks,'automaticReplay':False,'oldEnrollmentRevoked':True,'freshScopeCallbacks':1})
            return {'result':'PASS','kind':'TEST_ONLY_NATIVE_DELIVERY_RECOVERY','cases':cases,'cppProvenance':provenance,'projectionTransport':projection['transport'],'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--child',type=Path,help=argparse.SUPPRESS)
    for name in ['cpp-root','ci-root','localai-root']:p.add_argument('--'+name,type=Path)
    a=p.parse_args()
    if a.child:child(a.child)
    else:
        if any(x is None for x in [a.cpp_root,a.ci_root,a.localai_root]):p.error('Explicit sibling roots required')
        print(json.dumps(run(a.cpp_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
