#!/usr/bin/env python3
"""Reproduce one draft meter/history checkpoint for optional device initialization."""
import argparse
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import hashlib
import json
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parents[1]
def encode(x):return json.dumps(x,indent=2)+'\n'
def sha(x):return hashlib.sha256(encode(x).encode()).hexdigest()
def iso(x):return x.isoformat(timespec='milliseconds').replace('+00:00','Z')

def outputs(root):
    base=json.loads((root/'assets/import-carbon-ledger.json').read_text())
    device=json.loads((root/'assets/storage-proposal-screen.json').read_text())
    meter=json.loads((root/'assets/meter-energy-profile.json').read_text())
    model=next(m for m in json.loads((root/'assets/sunspec-power-profile.json').read_text())['models'] if m['modelId']==203)
    end=datetime(2026,11,25,tzinfo=timezone.utc);start=end-timedelta(hours=1);evaluation=iso(end+timedelta(seconds=1))
    def endpoint(i):
        block=bytearray(model['registerCount']*2)
        struct.pack_into('>HH',block,0,203,model['registerCount']-2)
        struct.pack_into('>h',block,model['powerOffset']*2,6000);struct.pack_into('>h',block,model['scaleOffset']*2,0)
        struct.pack_into('>I',block,meter['points']['TotWhImp']['offset']*2,1000000+i*150000)
        struct.pack_into('>I',block,meter['points']['TotWhExp']['offset']*2,100000)
        struct.pack_into('>h',block,meter['points']['TotWh_SF']['offset']*2,-2)
        return {**deepcopy(base['rows'][0]['meterInterval']['start']),'observedAt':iso(start+timedelta(minutes=15*i)),'receivedAt':iso(start+timedelta(minutes=15*i,milliseconds=100)),'counterEpochId':'synthetic.device-opening.1','sourceIdentity':{'sourceSystemId':'synthetic.storage.component','namespaceUri':'urn:energy:synthetic:sunspec','identifier':'REF01.pcc.203'},'blockHex':block.hex()}
    ledger={**deepcopy(base),'evaluationAt':evaluation,'rows':[]}
    events=[]
    for i in range(4):
        interval={**deepcopy(base['rows'][0]['meterInterval']),'start':endpoint(i),'end':endpoint(i+1),'evaluationAt':evaluation,'sourceProjection':device['sourceProjection'],'sourceProjectionSHA256':device['sourceProjectionSHA256']}
        factor={**deepcopy(base['rows'][0]['factor']),'revision':'synthetic.device-opening.v1','intervalStart':interval['start']['observedAt'],'intervalEnd':interval['end']['observedAt'],'issuedAt':interval['end']['receivedAt'],'validUntil':iso(end+timedelta(days=1)),'intensity':'100'}
        identity='opening.interval.'+str(i+1);ledger['rows'].append({'id':identity,'meterInterval':interval,'factor':factor})
        events.append({'id':'opening.charge.'+str(i+1),'type':'CHARGE_ALLOCATION','at':interval['end']['observedAt'],'sourceRowId':identity,'inputAcKWh':'1','storedKWh':'0.9'})
    interval_path='assets/storage-device-opening-meter-interval.json'
    ledger.update(sourceInterval=interval_path,sourceIntervalSHA256=sha(ledger['rows'][0]['meterInterval']))
    ledger_path='assets/storage-device-opening-source-ledger.json';history_path='assets/storage-device-opening-history.json'
    history={'schemaVersion':'1.1.0','kind':'SYNTHETIC_STORAGE_CARBON_ALLOCATION','sourceLedger':ledger_path,'sourceLedgerSHA256':sha(ledger),'storageAssetId':'fixture.battery-inverter','evaluationAt':evaluation,'accountingUse':'RETROSPECTIVE_ONLY','initialInventory':{'status':'KNOWN_EMPTY_SYNTHETIC','storedKWh':'0','carriedGCO2e':'0'},'accountingPolicy':'DRAFT_WELL_MIXED_POOL_EXPLICIT_IDLE_AUXILIARY_LOSSES','events':events,'engineeringReview':'PENDING','controlAction':'DENY','behavioralCasesRun':0}
    profile={'schemaVersion':'1.0.0','kind':'TEST_ONLY_REPLAY_BOUND_DEVICE_OPENING','historyPath':history_path,'historySHA256':sha(history),'storedEnergyKWh':'3.6','carriedGCO2e':'400','previousStorageKw':'-4','intervalHours':'0.25','observedAt':iso(end),'evaluationAt':evaluation,'meterEndpoint':endpoint(4),'sourceHandoff':'DECLARED_SYNTHETIC_SNAPSHOT_NOT_AUTHENTICATED_SENSOR_HANDOFF','engineeringReview':'PENDING','controlAction':'DENY','operationallyAuthorized':False}
    return {interval_path:ledger['rows'][0]['meterInterval'],ledger_path:ledger,history_path:history,'assets/storage-device-opening-profile.json':profile}

def check(root):
    try:return ['Device opening fixture drift: '+p for p,x in outputs(root).items() if not (root/p).is_file() or (root/p).read_text()!=encode(x)]
    except (OSError,ValueError,KeyError,TypeError,StopIteration) as e:return [str(e)]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.write:
        for path,value in outputs(ROOT).items():(ROOT/path).write_text(encode(value))
    errors=check(ROOT);print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors}));raise SystemExit(bool(errors))
