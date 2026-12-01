#!/usr/bin/env python3
"""TEST_ONLY real mTLS/signatures/durable replay protection into native RE/PE gate."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch
import authenticated_observation_ingress as ingress_module
from observation_inbox import ObservationInbox, configuration, now
from simulator_evidence import sign
from writer_authority import WriterAuthority
from authority_bootstrap import AuthorityBootstrap
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from native_observation_core import NativeObservationCore, build_native_library
from run_sunspec_peer_probe import module, environment, context, pin, pair, ROOT

from projection_tls import session as projection_session

def run(cpp_root,ci_root,localai_root):
    pki=module('energy_native_ingress_pki',ci_root/'scripts/lib/re_pki.py')
    tls=module('energy_native_ingress_tls',localai_root/'services/api/core/lane_tls.py')
    normal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    false=bytearray(normal);false[14:16]=(10000).to_bytes(2,'big')
    with tempfile.TemporaryDirectory(prefix='energy-auth-native-') as tmp,environment({'RE_PKI_DIR':str(Path(tmp)/'pki'),'INSTANCE_CLOCK_DIR':str(Path(tmp)/'clocks')}),build_native_library(cpp_root) as (lib,provenance):
        pki.init();pki.issue('server','server',[],['127.0.0.1'],None);pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client')
        server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert']);certificate=Path(sm['cert']).read_text()
        pki.issue('projection-server','server',[],['127.0.0.1'],None)
        projection_material=pki.paths('projection-server')
        profile=json.loads((ci_root/'config/transport-profile.json').read_text())
        with projection_session(projection_material,cm,profile) as projection:
            cfg=configuration(sp,30000,simulator_epoch='native-ingress.boot.1')
            directory=Path(tmp)/'inbox';store=ObservationInbox.create(directory,cfg)
            authority=WriterAuthority.create_test_only(Path(tmp)/'writers')
            bootstrap_path=Path(tmp)/'bootstrap.json'
            bootstrap_pin=AuthorityBootstrap.provision_test_only(bootstrap_path,authority)
            bootstrap=AuthorityBootstrap(bootstrap_path,bootstrap_pin,authority.path.parent)
            bootstrap.admin().enroll_test_only(WriterGrant.scope_for(store))
            scoped=bootstrap.scoped_ingress(WriterGrant.scope_for(store))
            grant=WriterGrant.issue_test_only(store,scoped,lease_ms=1000)
            core=NativeObservationCore(lib,grant)
            try:
                ingress=AuthenticatedObservationIngress(store,grant,core)
                results=[]
                for seq,block in [(1,normal),(2,bytes(false)),(3,normal)]:
                    observed=now()
                    receipt,served,error,server_error=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
                    if error or server_error or receipt['sequence']!=seq:raise ValueError('Authenticated native acquisition failed')
                    statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':cfg['simulatorEpoch'],'sequence':seq,'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
                    evidence=sign(statement,sm['key'])
                    result=ingress.deliver(seq,evidence,certificate);results.append(result['nativeResult'])
                    if seq==1:
                        time.sleep(1.05)
                        expired=core.attempt_simulation()
                        if expired['simulationInvoked'] or expired['simulationCallbacks']!=1:raise ValueError('Expired lease invoked simulation')
                if [r['simulationInvoked'] for r in results]!=[True,False,True] or results[-1]['simulationCallbacks']!=2:raise ValueError('Authenticated native gate dispositions incorrect')
                # Named owner-clock fixture: native lease is still live, owner grant is expired.
                with patch.object(ingress_module.time,'monotonic',return_value=grant.expires_monotonic):
                    owner_expired=core.attempt_simulation()
                if owner_expired['simulationInvoked'] or owner_expired['simulationCallbacks']!=2 or owner_expired['reason']!='OWNER_INVALID_AT_USE':raise ValueError('Owner expiry was not enforced at native use')
                reopened=ObservationInbox(directory,cfg)
                restarted_authority=WriterAuthority(authority.path.parent,authority.authority_id)
                restart_grant=WriterGrant.issue_test_only(reopened,bootstrap.scoped_ingress(WriterGrant.scope_for(reopened)),lease_ms=1000)
                restart_core=NativeObservationCore(lib,restart_grant)
                try:
                    restarted=AuthenticatedObservationIngress(reopened,restart_grant,restart_core)
                    if restart_core.attempt_simulation()['simulationCallbacks']!=0:raise ValueError('Restart restored a lease')
                    observed=now()
                    receipt,served,error,server_error=pair(server,client,sp,cp,normal,lambda port:reopened.poll(port,client))
                    if error or server_error or receipt['sequence']!=4:raise ValueError('Restart fresh acquisition failed')
                    statement={**statement,'sequence':4,'observedAt':observed,'blockSHA256':hashlib.sha256(normal).hexdigest()}
                    evidence=sign(statement,sm['key'])
                    fresh=restarted.deliver(4,evidence,certificate)
                    if not fresh['nativeResult']['simulationInvoked']:raise ValueError('Restart did not require/accept fresh authenticated ingress')
                    # A distinct authority handle commits revocation. The restarted session's
                    # in-memory state stays unchanged, so this exercises the durable fence.
                    bootstrap.admin().revoke(grant.enrollment_id)
                    denied=restart_core.attempt_simulation()
                    if denied['simulationInvoked'] or denied['simulationCallbacks']!=1 or denied['reason']!='OWNER_INVALID_AT_USE':raise ValueError('External durable revocation missed at native use')
                    reopened_authority=WriterAuthority(authority.path.parent,authority.authority_id)
                    try:WriterGrant.issue_test_only(reopened,reopened_authority)
                    except ValueError:pass
                    else:raise ValueError('Revoked writer was regranted after reopen')
                    try:reopened_authority.enroll_test_only(WriterGrant.scope_for(reopened))
                    except ValueError:pass
                    else:raise ValueError('Revoked writer epoch was re-enrolled')
                    try:reopened.consume_simulated(4,evidence,certificate)
                    except ValueError:pass
                    else:raise ValueError('Durable inbox replay accepted')
                finally:restart_core.close()
                # A named slow-owner fixture proves expiry is checked after authority I/O.
                latency_core=NativeObservationCore(lib,grant)
                try:
                    reads=[0]
                    def slow_owner():
                        reads[0]+=1
                        if reads[0]==2:time.sleep(1.05)
                        return True
                    latency_core.bind_owner(slow_owner)
                    fixtures=json.loads((ROOT/'candidate-machines/ENI_EXT_ObservationQualification.json').read_text())['machine']['inputSequences']
                    frame=next(f['events'][0] for f in fixtures if json.loads(f['metadata']['expectedOutputVector'])==[0,0,1]+[0]*13)
                    at=int(time.time()*1000)
                    latency=latency_core.deliver(frame,at,0,30000)
                    if latency['simulationInvoked'] or latency['simulationCallbacks']!=0:raise ValueError('Slow authority check exceeded lease and invoked simulation')
                finally:latency_core.close()
                return {'result':'PASS','kind':'TEST_ONLY_AUTHENTICATED_NATIVE_INGRESS','transport':served['transport'],'projectionTransport':projection['transport'],'provenance':provenance,
                        'nativeDispositions':[r['simulationInvoked'] for r in results],'simulationCallbacks':2,'totalAuthenticatedSimulationCallbacks':3,'expiredLease':'REFUSED','replay':'REFUSED','replayAfterReopen':'REFUSED','restartedNativeCallbacks':1,'durableRevocationAtUse':'REFUSED_AFTER_EXTERNAL_COMMIT','regrantAfterReopen':'REFUSED','reenrollRevokedEpoch':'REFUSED','slowAuthorityLeaseExpiry':'REFUSED_NAMED_LATENCY_FIXTURE',
                        'bootstrapPinVerified':True,'scopedIngressUsed':True,'writerAuthorityId':authority.authority_id,'enrollmentId':grant.enrollment_id,'ownerExpiryAtUse':'REFUSED_INJECTED_OWNER_CLOCK','writerGrantSourcePins':dict(grant.pins),'grantRevision':grant.revision(),'stateAfterReopen':reopened.inspect(),'physicalTruthVerified':False,'acceptedDomainSourceActivationPerformed':False,
                        'operatingCommandGatewayImplemented':False,'controlAction':'DENY','behavioralCasesRun':0}
            finally:core.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True)
    for name in ['cpp','ci','localai']:p.add_argument('--'+name+'-root',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.cpp_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
