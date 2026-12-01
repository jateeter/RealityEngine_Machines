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
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from native_observation_core import NativeObservationCore, build_native_library
from run_sunspec_peer_probe import module, environment, context, pin, pair, ROOT

def run(cpp_root,ci_root,localai_root):
    pki=module('energy_native_ingress_pki',ci_root/'scripts/lib/re_pki.py')
    tls=module('energy_native_ingress_tls',localai_root/'services/api/core/lane_tls.py')
    normal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    false=bytearray(normal);false[14:16]=(10000).to_bytes(2,'big')
    with tempfile.TemporaryDirectory(prefix='energy-auth-native-') as tmp,environment({'RE_PKI_DIR':str(Path(tmp)/'pki'),'INSTANCE_CLOCK_DIR':str(Path(tmp)/'clocks')}),build_native_library(cpp_root) as (lib,provenance):
        pki.init();pki.issue('server','server',[],['127.0.0.1'],None);pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client')
        server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert']);certificate=Path(sm['cert']).read_text()
        cfg=configuration(sp,30000,simulator_epoch='native-ingress.boot.1')
        directory=Path(tmp)/'inbox';store=ObservationInbox.create(directory,cfg)
        grant=WriterGrant.issue_test_only(store,lease_ms=1000)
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
            # Durable replay remains refused after reopening the inbox; failure revokes this grant/core.
            reopened=ObservationInbox(directory,cfg)
            replay_ingress=ingress
            try:replay_ingress.deliver(3,evidence,certificate)
            except ValueError:pass
            else:raise ValueError('Replayed authenticated receipt reached native core')
            denied=core.attempt_simulation()
            if denied['simulationInvoked'] or denied['simulationCallbacks']!=2:raise ValueError('Revoked ingress invoked simulation')
            restart_grant=WriterGrant.issue_test_only(reopened)
            restart_core=NativeObservationCore(lib,restart_grant)
            try:
                restarted=AuthenticatedObservationIngress(reopened,restart_grant,restart_core)
                try:restarted.deliver(3,evidence,certificate)
                except ValueError:pass
                else:raise ValueError('Replay after reopen reached restarted core')
                if restart_core.attempt_simulation()['simulationCallbacks']!=0:raise ValueError('Restart replay invoked simulation')
            finally:restart_core.close()
            return {'result':'PASS','kind':'TEST_ONLY_AUTHENTICATED_NATIVE_INGRESS','transport':served['transport'],'provenance':provenance,
                    'nativeDispositions':[r['simulationInvoked'] for r in results],'simulationCallbacks':2,'expiredLease':'REFUSED','replay':'REFUSED','replayAfterReopen':'REFUSED','restartedNativeCallbacks':0,
                    'ownerExpiryAtUse':'REFUSED_INJECTED_OWNER_CLOCK','writerGrantSourcePins':dict(grant.pins),'grantRevision':grant.revision(),'stateAfterReopen':reopened.inspect(),'physicalTruthVerified':False,'acceptedDomainSourceActivationPerformed':False,
                    'operatingCommandGatewayImplemented':False,'controlAction':'DENY','behavioralCasesRun':0}
        finally:core.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True)
    for name in ['cpp','ci','localai']:p.add_argument('--'+name+'-root',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.cpp_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
