#!/usr/bin/env python3
"""TEST_ONLY three distinct C++ candidate cores; not the C++/LSP/Scala voting quorum."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from native_observation_core import NativeObservationCore, build_native_library
from native_observation_fanout import RequiredNativeFanout
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from simulator_evidence import sign
from writer_authority import WriterAuthority
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair

MEMBERS=('cpp.local.1','cpp.local.2','cpp.local.3')


def run(cpp_root,ci_root,localai_root):
    pki=module('fanout_pki',ci_root/'scripts/lib/re_pki.py');tls=module('fanout_tls',localai_root/'services/api/core/lane_tls.py')
    normal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    held=bytearray(normal);held[14:16]=(10000).to_bytes(2,'big')
    profile=json.loads((ci_root/'config/transport-profile.json').read_text())
    with tempfile.TemporaryDirectory(prefix='energy-native-fanout-') as td,environment({'RE_PKI_DIR':str(Path(td)/'pki'),'INSTANCE_CLOCK_DIR':str(Path(td)/'clocks')}),build_native_library(cpp_root) as (library,provenance):
        root=Path(td);pki.init()
        for name,role,ips in [('meter','server',['127.0.0.1']),('worker','server',['127.0.0.1']),('collector','client',[])]:pki.issue(name,role,[],ips,None)
        meter,worker,collector=[pki.paths(n) for n in ['meter','worker','collector']]
        server,client=context(tls,meter,True),context(tls,collector);sp,cp=pin(meter['cert']),pin(collector['cert']);cert=Path(meter['cert']).read_text()
        def acquire(store,block):
            observed=now();r,s,e,se=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
            if e or se or not s['readServed'] or s['writeApplied']:raise ValueError('Fanout authenticated acquisition failed')
            statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':store.config['simulatorEpoch'],'sequence':r['sequence'],'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
            return r['sequence'],sign(statement,meter['key'])
        with session(worker,collector,profile) as projection:
            policy=WriterAuthority.create_test_only(root/'authority');boot_path=root/'bootstrap.json';boot_pin=AuthorityBootstrap.provision_test_only(boot_path,policy)
            boot=AuthorityBootstrap(boot_path,boot_pin,policy.path.parent)
            store=ObservationInbox.create(root/'inbox',configuration(sp,60000,simulator_epoch='fanout.original'))
            scope=WriterGrant.scope_for(store);enrollment=boot.admin().enroll_test_only(scope)
            grant=WriterGrant.issue_test_only(store,boot.scoped_ingress(scope),lease_ms=1000)
            members={key:NativeObservationCore(library,grant) for key in MEMBERS}
            try:
                fanout=RequiredNativeFanout(MEMBERS,members);bridge=AuthenticatedObservationIngress(store,grant,fanout)
                dispositions=[]
                for block in [normal,bytes(held),normal]:
                    seq,evidence=acquire(store,block);result=bridge.deliver(seq,evidence,cert)['nativeResult']
                    dispositions.append(result['simulationInvoked'])
                    if set(result['memberResults'])!=set(MEMBERS) or store.native_deliveries()[-1]['status']!='ACKNOWLEDGED':raise ValueError('Fanout missed required acknowledgement')
                if dispositions!=[True,False,True] or [result['memberResults'][key]['simulationCallbacks'] for key in MEMBERS]!=[2,2,2]:raise ValueError('Native fanout dispositions differ')
                # Actual unavailable member, not a forged native reply. Member 1 can
                # already run before member 2 fails: that callback cannot be undone.
                members[MEMBERS[1]].close()
                seq,evidence=acquire(store,normal)
                try:bridge.deliver(seq,evidence,cert)
                except ValueError:pass
                else:raise ValueError('Partial fanout reported success')
                if store.inspect()['consumed']!=4 or store.native_deliveries()[-1]['status']!='PENDING' or policy.is_active(enrollment,scope):raise ValueError('Partial delivery failed to preserve uncertainty/revoke')
                denied=[]
                for key in [MEMBERS[0],MEMBERS[2]]:
                    value=members[key].attempt_simulation()
                    if value['simulationInvoked']:raise ValueError('Partial fanout left a live native lease')
                    denied.append(value['simulationCallbacks'])
                if denied!=[3,2]:raise ValueError('Unexpected partial fanout history')
                reopened=ObservationInbox(store.path.parent,store.config)
                try:WriterGrant.issue_test_only(reopened,boot.scoped_ingress(WriterGrant.scope_for(reopened)))
                except ValueError:pass
                else:raise ValueError('Failed fanout enrollment regranted')
            finally:
                for core in members.values():core.close()
            fresh=ObservationInbox.create(root/'fresh',configuration(sp,60000,simulator_epoch='fanout.fresh'))
            fresh_scope=WriterGrant.scope_for(fresh);boot.admin().enroll_test_only(fresh_scope)
            fresh_grant=WriterGrant.issue_test_only(fresh,boot.scoped_ingress(fresh_scope),lease_ms=1000)
            recovered_members={key:NativeObservationCore(library,fresh_grant) for key in MEMBERS}
            try:
                recovered=RequiredNativeFanout(MEMBERS,recovered_members);bridge=AuthenticatedObservationIngress(fresh,fresh_grant,recovered)
                cold=recovered.attempt_simulation()
                if cold['simulationInvoked'] or any(r['simulationCallbacks']!=0 for r in cold['memberResults'].values()):raise ValueError('Fanout restart restored native leases')
                seq,evidence=acquire(fresh,normal);requalified=bridge.deliver(seq,evidence,cert)['nativeResult']
                if not requalified['simulationInvoked'] or any(r['simulationCallbacks']!=1 for r in requalified['memberResults'].values()):raise ValueError('Fresh all-required fanout failed')
            finally:
                for core in recovered_members.values():core.close()
            return {'result':'PASS','kind':'TEST_ONLY_LOCAL_CPP_REQUIRED_FANOUT','requiredMembers':list(MEMBERS),'healthyDispositions':dispositions,'healthyCallbacksPerMember':[2,2,2],'partialCallbacksBeforeRevoke':{'cpp.local.1':3,'cpp.local.3':2},'partialDelivery':'REFUSED_PENDING_INTENT','oldEnrollmentRegrant':'REFUSED','leasesAfterPartialFailure':'DENIED','restoredLease':False,'freshCallbacksPerMember':[1,1,1],'cppProvenance':provenance,'projectionTransport':projection['transport'],'crossEngineQuorumQualified':False,'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True)
    for key in ['cpp-root','ci-root','localai-root']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.cpp_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
