#!/usr/bin/env python3
"""TEST_ONLY actual signed mTLS acquisition -> durable owner -> mTLS Lisp/Scala gates."""
import argparse
from datetime import datetime,timezone
import sys
import hashlib
import json
import os
from pathlib import Path
import time
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from authority_bootstrap import AuthorityBootstrap
from build_voter_workers import build
from native_observation_core import build_native_library, NativeObservationCore
from native_observation_fanout import RequiredNativeFanout
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from simulator_evidence import sign
from tls_native_worker import TlsNativeWorker
from writer_authority import WriterAuthority
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair


def run(cpp,lsp,scala,ci,localai,compiler,library,reflect,dependencies,uuid,quicklisp,work,*,worker_names=('lsp','scala'),worker_builder=None,worker_type=TlsNativeWorker,group_factory=None):
    if worker_names not in [('lsp','scala'),('go',),('rust',),('lsp','scala','rust','go')]:raise ValueError('Explicit native worker profile required')
    if worker_names==('lsp','scala','rust','go') and not callable(group_factory):raise ValueError('Role-separated group factory required')
    if worker_names!=('lsp','scala') and not callable(worker_builder):raise ValueError('Explicit follower build required')
    commands,provenance=(worker_builder(work) if worker_builder is not None else build(cpp,lsp,scala,compiler,library,reflect,dependencies,uuid,quicklisp,work))
    pki=module('owner_worker_pki',ci/'scripts/lib/re_pki.py')
    tls=module('owner_worker_tls',localai/'services/api/core/lane_tls.py')
    profile=json.loads((ci/'config/transport-profile.json').read_text())
    normal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex']);held=bytearray(normal);held[14:16]=(10000).to_bytes(2,'big')
    with environment({'RE_PKI_DIR':str(work/'pki'),'INSTANCE_CLOCK_DIR':str(work/'clocks'),'INSTANCE_KLINE_DIR':str(work/'klines')}),build_native_library(cpp) as (native_library,cpp_provenance):
        pki.init()
        for name,role,ips in [('meter','server',['127.0.0.1']),('projection','server',['127.0.0.1']),('owner','server',['127.0.0.1']),('collector','client',[])]+[(name,'client',[]) for name in worker_names]:pki.issue(name,role,[],ips,None)
        meter,projection,owner,collector=[pki.paths(n) for n in ['meter','projection','owner','collector']]
        server,client=context(tls,meter,True),context(tls,collector);sp,cp=pin(meter['cert']),pin(collector['cert']);certificate=Path(meter['cert']).read_text()
        policy=WriterAuthority.create_test_only(work/'authority');boot_path=work/'bootstrap.json';boot_pin=AuthorityBootstrap.provision_test_only(boot_path,policy)
        boot=AuthorityBootstrap(boot_path,boot_pin,policy.path.parent)
        def acquire(store,block):
            observed=now();receipt,served,error,se=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
            if error or se or not served['readServed'] or served['writeApplied']:raise ValueError('Authenticated voter acquisition failed')
            statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':store.config['simulatorEpoch'],'sequence':receipt['sequence'],'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
            return receipt['sequence'],sign(statement,meter['key'])
        transports=[];worker_number=0
        def remote(worker,grant,expected_server=None):
            nonlocal worker_number
            worker_number+=1;material=pki.paths(worker);env=os.environ.copy()
            env.update({'RE_TLS_CERT':str(material['cert']),'RE_TLS_KEY':str(material['key']),'RE_TLS_CA':str(material['ca']),'RE_TLS_CRL':str(material['crl']),
                        'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'})
            core=worker_type(worker,grant,owner if expected_server is None else expected_server,material,context(tls,owner,True),profile,work/(worker+'-'+str(worker_number)),commands[worker],env)
            transports.append(core.transport);return core
        with session(projection,collector,profile):
            store=ObservationInbox.create(work/'inbox',configuration(sp,60000,simulator_epoch='voters.auth.1'))
            scope=WriterGrant.scope_for(store);enrollment=boot.admin().enroll_test_only(scope)
            grant=WriterGrant.issue_test_only(store,boot.scoped_ingress(scope),lease_ms=1000)
            cores={'cpp':NativeObservationCore(native_library,grant)}
            try:
                for worker in worker_names:cores[worker]=remote(worker,grant)
                fanout=group_factory(cores,grant) if group_factory is not None else RequiredNativeFanout(['cpp',*worker_names],cores);bridge=AuthenticatedObservationIngress(store,grant,fanout)
                cold=fanout.attempt_simulation()
                if cold['simulationInvoked'] or cold['simulationCallbacks']!=0:raise ValueError('Worker startup restored a lease')
                dispositions=[]
                for block in [normal,bytes(held),normal]:
                    seq,evidence=acquire(store,block);result=bridge.deliver(seq,evidence,certificate)['nativeResult'];dispositions.append(result['simulationInvoked'])
                if dispositions!=[True,False,True] or result['simulationCallbacks']!=2:raise ValueError('Authenticated voter decisions disagree')
                time.sleep(1.05);expired=fanout.attempt_simulation()
                if expired['simulationInvoked'] or expired['simulationCallbacks']!=2:raise ValueError('Worker lease expiry failed')
                seq,evidence=acquire(store,normal);fresh=bridge.deliver(seq,evidence,certificate)['nativeResult']
                if fresh['simulationCallbacks']!=3 or not fresh['simulationInvoked']:raise ValueError('Worker fresh recovery failed')
                boot.admin().revoke(enrollment);revoked=fanout.attempt_simulation()
                if revoked['simulationInvoked'] or revoked['simulationCallbacks']!=3 or revoked['reason']!='OWNER_INVALID_AT_USE':raise ValueError('Worker durable revocation was missed')
                try:WriterGrant.issue_test_only(store,boot.scoped_ingress(scope))
                except ValueError:pass
                else:raise ValueError('Revoked voter scope regranted')
                if any(r['status']!='ACKNOWLEDGED' for r in store.native_deliveries()):raise ValueError('Verified delivery was not durably acknowledged')
            finally:
                for core in cores.values():core.close()
            negatives={}
            def new_scope(label):
                st=ObservationInbox.create(work/(label+'-inbox'),configuration(sp,60000,simulator_epoch=label))
                sc=WriterGrant.scope_for(st);en=boot.admin().enroll_test_only(sc)
                gr=WriterGrant.issue_test_only(st,boot.scoped_ingress(sc),lease_ms=1000)
                return st,sc,en,gr
            for worker in worker_names:
                for case in ['tampered-signature','replay','owner-lost-at-use','worker-loss']:
                    label=worker+'.'+case;st,sc,en,gr=new_scope(label);core=remote(worker,gr)
                    try:
                        ingress=AuthenticatedObservationIngress(st,gr,core)
                        if core.attempt_simulation()['simulationCallbacks']!=0:raise ValueError('New worker restored callbacks')
                        seq,ev=acquire(st,normal)
                        if case=='tampered-signature':ev['statement']['quality']='BAD'
                        if case=='owner-lost-at-use':
                            original=core._owner;calls=[0]
                            def revoking_owner():
                                calls[0]+=1
                                if calls[0]==2:boot.admin().revoke(en)
                                return original()
                            core._owner=revoking_owner
                        if case=='worker-loss':
                            core._process.kill();core._process.wait(timeout=5)
                        try:
                            ingress.deliver(seq,ev,certificate)
                            if case=='replay':ingress.deliver(seq,ev,certificate)
                        except (OSError,ValueError):pass
                        else:raise ValueError(label+' unexpectedly succeeded')
                        if policy.is_active(en,sc):raise ValueError(label+' failed to revoke enrollment')
                        state=st.inspect()
                        if case=='tampered-signature':
                            if state['consumed']!=0 or st.native_deliveries():raise ValueError('Tampered evidence changed consumption state')
                        elif state['consumed']!=1:raise ValueError('Failed native delivery lost durable receipt state')
                        if case in ['owner-lost-at-use','worker-loss'] and st.native_deliveries()[0]['status']!='PENDING':raise ValueError('Uncertain worker delivery was acknowledged')
                        if case!='worker-loss':
                            denied=core.attempt_simulation()
                            if denied['simulationInvoked'] or denied['simulationCallbacks']!=int(case=='replay'):raise ValueError(label+' invoked an unauthorized callback')
                        negatives[label]='REFUSED'
                    finally:core.close()
                # Same trusted CA and host, wrong leaf pin: native clients must reject.
                label=worker+'.wrong-server-pin';st,sc,en,gr=new_scope(label)
                try:
                    bad=remote(worker,gr,expected_server=meter)
                except (OSError,ValueError):negatives[label]='REFUSED'
                else:bad.close();raise ValueError('Native worker accepted wrong server pin')
                finally:boot.admin().revoke(en)
                other_file=work/(worker+'-other-material.json');other_file.write_text(json.dumps({k:str(v) if v is not None else None for k,v in collector.items()}));other_file.chmod(0o600)
                for mode in ['unauthorized','missing-client','tls12','nonprofile-suite','plaintext']:
                    label=worker+'.listener.'+mode;st,sc,en,gr=new_scope(label);material=pki.paths(worker)
                    command=[sys.executable,str(ROOT/'tools/voter_bridge/tls_refusal_fixture.py'),'--test-only','--mode',mode,'--other-material',str(other_file)]
                    try:
                        bad=worker_type(worker,gr,owner,material,context(tls,owner,True),profile,work/(label+'-peer'),command,os.environ.copy())
                    except (OSError,ValueError):negatives[label]='REFUSED'
                    else:bad.close();raise ValueError('Owner listener accepted '+label)
                    finally:boot.admin().revoke(en)
                # Reloaded CA revocation state must reject the retired native identity.
                pki.revoke(worker)
                label=worker+'.revoked-client';st,sc,en,gr=new_scope(label)
                try:bad=remote(worker,gr)
                except (OSError,ValueError):negatives[label]='REFUSED'
                else:bad.close();raise ValueError('Owner accepted revoked native worker')
                finally:boot.admin().revoke(en)
            return {'result':'PASS','at':datetime.now(timezone.utc).isoformat(),'negativeProbes':negatives,'referenceMembers':['cpp',*worker_names],'threeVoterAuthenticatedComparison':'NOT_RUN' if worker_names!=('lsp','scala') else 'BOUNDED_WORKER_PROFILE','kind':'TEST_ONLY_AUTHENTICATED_NATIVE_VOTER_WORKERS' if worker_names==('lsp','scala') else 'TEST_ONLY_AUTHENTICATED_FOLLOWER_WITH_CPP_REFERENCE' ,'healthyDispositions':dispositions,'callbacksPerVoter':3,'leaseExpiry':'DENIED','durableRevocationAtUse':'DENIED','regrant':'REFUSED','transports':transports,'buildProvenance':provenance,'cppNativeProvenance':cpp_provenance,'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN','followerParity':'NOT_RUN'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True)
    for name in ['cpp-root','lsp-root','scala-root','ci-root','localai-root','scala-compiler','scala-library','scala-reflect','scala-dependencies','scala-pe-uuid','quicklisp','work-dir']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    r=run(a.cpp_root.resolve(),a.lsp_root.resolve(),a.scala_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve(),a.scala_compiler.resolve(),a.scala_library.resolve(),a.scala_reflect.resolve(),a.scala_dependencies.resolve(),a.scala_pe_uuid.resolve(),a.quicklisp.resolve(),a.work_dir.resolve())
    (a.work_dir/'authenticated-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['buildProvenance','cppNativeProvenance']},indent=2))
