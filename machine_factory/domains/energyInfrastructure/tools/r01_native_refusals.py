"""Opt-in R01-C02 refusals at the selected actual AC01 preparation gate."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib,json,time
from pathlib import Path
from ac01_dispatch import prepare_profile,load_scenario
from ac01_utility_source import UtilityRequestSource,MAX_AGE_MS
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from run_sunspec_peer_probe import context,pin
from simulator_evidence import sign
from utility_tls_peer import pair


def probe(request,plant,relay,utility,consumer,tls):
    before=plant.export();before_relay=relay.snapshot();state=plant.state_token()['expectedStateSHA256']
    source=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],request['ac01UtilityEvidence']['statement']['plantBindingSHA256'])
    intake=source.inspect();rows=[]
    scenario,_=load_scenario();step=request['ac01Step']
    previous=F(scenario['parameters']['previousStorageKw'] if step==0 else scenario['schedule'][step-1]['storagePowerKw'])
    micro=int((previous+F('3.000001'))*1000000);step_over=('-' if micro<0 else '')+str(abs(micro)//1000000)+'.'+str(abs(micro)%1000000).zfill(6)
    # All alternates are deliberately outside the accepted exact five requests.
    variants=[('charge-over',{'storagePowerKw':'-4.000001'}),('discharge-over',{'storagePowerKw':'4.000001'}),
              ('step-over',{'storagePowerKw':step_over}),
              ('import-over',{'utilityPccTargetKw':'6.000001'}),('export-over',{'utilityPccTargetKw':'-2.000001'}),
              ('changed-state',{'stateSHA256':'e'*64}),('changed-journal',{'journalSHA256':'e'*64}),
              ('load-change',{'otherDemandKw':'1.1'}),('pv-change',{'pvGenerationKw':'1.1'}),
              ('reserve-opening-change',{'storedEnergyKWh':'3'}),('capacity-opening-change',{'storedEnergyKWh':'10'}),
              ('efficiency-change',{'dischargeEfficiency':'0.72'}),('interval-change',{'intervalHours':'0.250001'}),
              ('stale-utility',{'issuedAtMs':int(time.time()*1000)-MAX_AGE_MS-10000}),
              ('future-utility',{'issuedAtMs':int(time.time()*1000)+60000})]
    if step!=0:variants=[('changed-state',{'stateSHA256':'e'*64})]
    for name,changes in variants:
        if name=='stale-utility':changes={'issuedAtMs':int(time.time()*1000)-MAX_AGE_MS-10000}
        if name=='future-utility':changes={'issuedAtMs':int(time.time()*1000)+60000}
        body=deepcopy(request['ac01UtilityEvidence']['statement']);body.update(changes)
        received,served=pair(context(tls,utility,True),context(tls,consumer),pin(utility['cert']),pin(consumer['cert']),lambda:sign(body,utility['key']))
        if not served['readServed'] or served['writeApplied']:raise ValueError('Boundary utility transport differs')
        mutated={**request,'ac01UtilityEvidence':received['evidence']}
        def no_sample():raise AssertionError('Refused utility reached protection sampling')
        adapter=PreparedProtectedStorageAdapter(plant,relay,no_sample,lambda:int(time.time()*1000))
        try:prepare_profile(adapter,state,journal_sha(before),mutated)
        except ValueError as error:reason=str(error)
        else:raise ValueError('Out-of-scope R01 input reached a prepared command: '+name)
        expected=('Utility request is stale or future' if name in {'stale-utility','future-utility'} else 'Utility request schema differs' if name in {'load-change','pv-change','reserve-opening-change','capacity-opening-change','efficiency-change','interval-change'} else 'Utility request state/scenario/candidate/command differs')
        if reason!=expected:raise ValueError('R01 refusal reached an unexpected gate: '+name+': '+reason)
        if plant.export()!=before or relay.snapshot()!=before_relay or source.inspect()!=intake or adapter._prepared is not None or adapter.transaction_audit:
            raise ValueError('R01 refusal mutated plant/relay/intake or prepared an effect')
        rows.append({'id':str(request['ac01Step'])+':'+name,'result':'PASS','layer':'ACTUAL_SELECTED_AC01_PREPARATION_GATE_WITH_SHARED_PLANT_BEFORE_NATIVE_OWNER',
                     'refusal':reason,'fieldsChanged':changes,'requestSHA256':hashlib.sha256(json.dumps(received['evidence'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'stateSHA256':state,'journalSHA256':journal_sha(before),
                     'plantUnchanged':True,'relayUnchanged':True,'utilityConsumptionUnchanged':True,'commandPrepared':False,'capabilityMinted':False,'adapterCalls':0,
                     'transport':{'client':received['transport'],'server':served['transport']}})
    return rows
