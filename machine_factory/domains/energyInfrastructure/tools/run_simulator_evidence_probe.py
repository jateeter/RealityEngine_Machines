#!/usr/bin/env python3
"""TEST_ONLY detached simulator signatures paired with actual mTLS SunSpec polls."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import tempfile
from observation_inbox import ObservationInbox,configuration,now
from simulator_evidence import sign
from run_sunspec_peer_probe import module,environment,context,pin,pair,ROOT

from projection_tls import session as projection_session

def run(ci_root,localai_root):
    pki=module('energy_signed_pki',ci_root/'scripts/lib/re_pki.py');tls=module('energy_signed_tls',localai_root/'services/api/core/lane_tls.py')
    block=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    with tempfile.TemporaryDirectory(prefix='energy-signed-simulator-') as tmp,environment({'RE_PKI_DIR':str(Path(tmp)/'pki')}):
        pki.init();pki.issue('server','server',[],['127.0.0.1'],None);pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client');server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
        pki.issue('projection-server','server',[],['127.0.0.1'],None)
        projection_material=pki.paths('projection-server')
        profile=json.loads((ci_root/'config/transport-profile.json').read_text())
        with projection_session(projection_material,cm,profile) as projection:
            config=configuration(sp,30000,simulator_epoch='test-only.boot.1');directory=Path(tmp)/'inbox';store=ObservationInbox.create(directory,config);certificate=Path(sm['cert']).read_text();results=[]
            for sequence in [1,2]:
                observed=now()
                receipt,served,error,server_error=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
                if error or server_error or receipt['sequence']!=sequence:raise ValueError('Live simulator acquisition failed')
                statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':'test-only.boot.1','sequence':sequence,'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
                evidence=sign(statement,sm['key'])
                if sequence==2:
                    store=ObservationInbox(directory,config)
                    for invalid in [previous,{'statement':{**statement,'quality':'BAD'},'signature':evidence['signature']}]:
                        try:store.consume_simulated(2,invalid,certificate)
                        except ValueError:pass
                        else:raise ValueError('Replayed or tampered simulator evidence accepted')
                result=store.consume_simulated(sequence,evidence,certificate)
                if not result['simulatorEvidenceVerified'] or not result['observations']['allDataEligible'] or result['assetTruthQualified'] or result['nativeSourceWritten']:raise ValueError('Invalid simulator evidence disposition')
                results.append(result);previous=evidence
            return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_SIGNED_SIMULATOR_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','transport':served['transport'],'projectionTransport':projection['transport'],
                'state':store.inspect(),'replayedEvidenceAfterReopen':'REFUSED','tamperedSignature':'REFUSED','simulatorEvidenceVerified':True,'dataEligible':True,'scope':'SIGNED_SIMULATION_DATA_ONLY',
                'observations':[{'point':o['pointName'],'value':o['value'],'unit':o['unit']} for o in results[-1]['observations']['observations']],
                'assetTruthQualified':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
