#!/usr/bin/env python3
"""Explicit TEST_ONLY real TLS polls -> durable receipts -> held BEDES observations."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import tempfile
from observation_inbox import ObservationInbox,configuration
from run_sunspec_peer_probe import module,environment,context,pin,pair,ROOT

from projection_tls import session as projection_session

def run(ci_root,localai_root):
    pki=module('energy_inbox_pki',ci_root/'scripts/lib/re_pki.py');tls=module('energy_inbox_tls',localai_root/'services/api/core/lane_tls.py')
    block=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    with tempfile.TemporaryDirectory(prefix='energy-inbox-test-only-') as tmp,environment({'RE_PKI_DIR':str(Path(tmp)/'pki')}):
        pki.init();pki.issue('server','server',[],['127.0.0.1'],None);pki.issue('client','client',[],[],None)
        sm,cm=pki.paths('server'),pki.paths('client');server,client=context(tls,sm,True),context(tls,cm);sp,cp=pin(sm['cert']),pin(cm['cert'])
        pki.issue('projection-server','server',[],['127.0.0.1'],None)
        projection_material=pki.paths('projection-server')
        profile=json.loads((ci_root/'config/transport-profile.json').read_text())
        with projection_session(projection_material,cm,profile) as projection:
            config=configuration(sp,max_age_ms=30000);directory=Path(tmp)/'inbox';store=ObservationInbox.create(directory,config);peers=[]
            for sequence in [1,2]:
                receipt,served,error,server_error=pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
                if error or server_error or receipt['sequence']!=sequence or served['writeApplied'] or not served['readServed']:raise ValueError('Authenticated inbox poll failed')
                peers.append(served['transport'])
            try:store.consume(2)
            except ValueError:pass
            else:raise ValueError('Out-of-order receipt accepted')
            first=store.consume(1);store=ObservationInbox(directory,config)
            try:store.consume(1)
            except ValueError:pass
            else:raise ValueError('Replayed receipt accepted after reopen')
            second=store.consume(2)
            for result in [first,second]:
                if result['observations']['allDataEligible'] or result['observations']['sourceAuthenticated'] or result['nativeSourceWritten']:raise ValueError('Unqualified source authority promoted')
            return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_DURABLE_OBSERVATION_INBOX_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','transport':peers[0],
                'state':store.inspect(),'configurationSHA256':first['configurationSHA256'],'outOfOrder':'REFUSED','replayAfterReopen':'REFUSED','allDataEligible':False,'sourceQuality':'UNKNOWN',
                'rawPoints':[{'point':o['pointName'],'rawValue':o['rawValue'],'scaleExponent':o['scaleExponent']} for o in second['observations']['observations']],
                'timeBasis':first['timeBasis'],'clockConfidence':first['clockConfidence'],'assetTruthQualified':False,'deviceReplayProtectionVerified':False,'nativeSourceWritten':False,'simulationOnly':True,'controlAction':'DENY','behavioralCasesRun':0}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-only',action='store_true',required=True);p.add_argument('--ci-root',type=Path,required=True);p.add_argument('--localai-root',type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.ci_root.resolve(),a.localai_root.resolve()),indent=2))
