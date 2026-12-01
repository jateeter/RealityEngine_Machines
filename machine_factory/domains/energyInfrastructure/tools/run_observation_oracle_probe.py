#!/usr/bin/env python3
"""TEST_ONLY real authenticated, correctly signed false-data range-screen probe."""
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
    pki=module('energy_oracle_pki',ci_root/'scripts/lib/re_pki.py');tls=module('energy_oracle_tls',localai_root/'services/api/core/lane_tls.py')
    normal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex']);false=bytearray(normal);false[14:16]=(10000).to_bytes(2,'big')
    with tempfile.TemporaryDirectory(prefix='energy-oracle-probe-') as tmp,environment({'RE_PKI_DIR':str(Path(tmp)/'pki')}):
        pki.init();pki.issue('server','server',[],['127.0.0.1'],None);pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client');server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert']);certificate=Path(sm['cert']).read_text()
        pki.issue('projection-server','server',[],['127.0.0.1'],None)
        projection_material=pki.paths('projection-server')
        profile=json.loads((ci_root/'config/transport-profile.json').read_text())
        with projection_session(projection_material,cm,profile) as projection:
            config=configuration(sp,30000,simulator_epoch='oracle.boot.1');directory=Path(tmp)/'inbox';store=ObservationInbox.create(directory,config);results=[]
            for sequence,block in [(1,normal),(2,bytes(false))]:
                observed=now();receipt,served,error,server_error=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
                if error or server_error or receipt['sequence']!=sequence:raise ValueError('Oracle probe acquisition failed')
                statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':sp,'epoch':'oracle.boot.1','sequence':sequence,'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
                results.append(store.consume_simulated(sequence,sign(statement,sm['key']),certificate))
            good,bad=results
            if not good['observations']['allDataEligible'] or not bad['simulatorEvidenceVerified'] or bad['observations']['allDataEligible'] or bad['observations']['observations'][1]['value'] is not None or bad['plausibility']['disposition']!='HOLD':raise ValueError('Signed false observation bypassed independent oracle')
            reopened=ObservationInbox(directory,config)
            return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_SIGNED_FALSE_OBSERVATION_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','transport':served['transport'],'projectionTransport':projection['transport'],
                'normalSourceDraft':good['nativeSourceDraft'],'heldSourceDraft':bad['nativeSourceDraft'],'normalDataEligible':True,'falseDataSignatureVerified':True,'falseDataEligible':False,'signedSourceQuality':bad['observations']['sourceQuality'],'falseVoltageRaw':bad['observations']['observations'][1]['rawValue'],'falseVoltageUsableValue':None,
                'plausibility':bad['plausibility'],'stateAfterReopen':reopened.inspect(),'physicalTruthVerified':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
