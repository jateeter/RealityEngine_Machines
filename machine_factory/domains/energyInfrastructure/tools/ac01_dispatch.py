"""Fixed TEST_ONLY AC01 utility profile; explicit complete-case blockers remain."""
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib,json
from pathlib import Path
from durable_storage import ROOT,encode
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from process_reconciliation import journal_sha
from shared_plant_stream import SharedPlantSnapshot,CommittedPlantSnapshot

SCENARIO='assets/ac01-dispatch-scenario.json'
CRITERIA=('PRE01','PRE02','PRE03','AC01_SCHEDULE','AC01_PCC','AC01_RAMP','AC01_PROTECTION','AC01_ELECTRICAL','AC01_SERVICE','EVIDENCE_ORACLE')
OBSERVED={'PRE01','PRE02','AC01_SCHEDULE','AC01_PCC','AC01_PROTECTION','EVIDENCE_ORACLE'}

def load_scenario(root=ROOT):
    raw=(root/SCENARIO).read_bytes();s=json.loads(raw)
    if (s['kind']!='TEST_ONLY_AC01_HELD_INTERVAL_DISPATCH_PROFILE' or s['caseId']!='AC01'
            or s['hardwareMode']!='SIMULATED_REQUIRED_HARDWARE' or s['engineeringReview']!='PENDING'
            or s['completeCaseExecuted'] is not False or s['operationallyAuthorized'] is not False
            or s['controlAction']!='DENY' or s['genericAssetsAllowed'] is not True):
        raise ValueError('Explicit incomplete generic TEST_ONLY AC01 profile required')
    required={'acceptance/cases.json','assets/generic-storage-screen-profile.json','assets/generic-protection-profile.json','assets/storage-device-opening-profile.json'}
    if set(s['sourcePins'])!=required:raise ValueError('AC01 source pins incomplete')
    for name,sha in s['sourcePins'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:raise ValueError('AC01 pinned input changed')
    if tuple(c['id'] for c in s['criteria'])!=CRITERIA:raise ValueError('AC01 criterion omitted or reordered')
    for criterion in s['criteria']:
        if criterion['partialExecutionObservation'] is not (criterion['id'] in OBSERVED):raise ValueError('AC01 unqualified criterion promoted')
        if criterion['id'] not in OBSERVED and not criterion['blocker']:raise ValueError('AC01 missing blocker')
    if s['parameters']!={'powerUnit':'kW','energyUnit':'kWh','intervalUnit':'h','intervalHours':'0.25','openingStoredKWh':'3.6','criticalDemandKw':'2','otherDemandKw':'1','pvGenerationKw':'1','previousStorageKw':'-4','chargeEfficiency':'0.9','dischargeEfficiency':'0.8','maxCommandLifetimeMs':1000}:
        raise ValueError('AC01 fixed parameter scope changed')
    if len(s['schedule'])!=5 or [r['id'] for r in s['schedule']]!=['ac01.utility.'+str(i) for i in range(5)]:raise ValueError('Exact five-step AC01 schedule required')
    if [r['storagePowerKw'] for r in s['schedule']]!=['-4','-1','2','3','0']:raise ValueError('Unreviewed AC01 command sequence')
    oracle(s) # Cross-check declared independent expectations before native work.
    return s,hashlib.sha256(raw).hexdigest()

def oracle(s):
    p=s['parameters'];energy=F(p['openingStoredKWh']);dt=F(p['intervalHours']);base=F(p['criticalDemandKw'])+F(p['otherDemandKw'])-F(p['pvGenerationKw'])
    imported=exported=charged=discharged=loss=F(0);rows=[]
    for row in s['schedule']:
        power=F(row['storagePowerKw']);net=base-power
        if power<0:
            ac=-power*dt;stored=ac*F(p['chargeEfficiency']);energy+=stored;charged+=ac;loss+=ac-stored
        else:
            ac=power*dt;depletion=ac/F(p['dischargeEfficiency']);energy-=depletion;discharged+=ac;loss+=depletion-ac
        imported+=max(net,F(0))*dt;exported+=max(-net,F(0))*dt
        if energy!=F(row['expectedStoredKWh']) or net!=F(row['utilityPccTargetKw']):raise ValueError('AC01 expected values disagree with independent arithmetic')
        rows.append({'storedKWh':energy,'pccKw':net,'importedKWh':imported,'exportedKWh':exported})
    expected=s['expectedTotals']
    actual={'importedKWh':imported,'exportedKWh':exported,'chargedInputKWh':charged,'dischargedOutputKWh':discharged,'conversionLossKWh':loss,'closingStoredKWh':energy}
    if any(actual[k]!=F(expected[k]) for k in actual):raise ValueError('AC01 total oracle differs')
    return rows


def prefix(store,step,s):
    if type(step) is not int or not 0<=step<5:raise ValueError('Explicit AC01 step ordinal required')
    journal=store.export();observation=store.observe()
    initialization={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':'assets/storage-device-opening-profile.json','profileSHA256':s['sourcePins']['assets/storage-device-opening-profile.json']}
    dynamic=journal['schemaVersion'] in ('1.2.0','1.3.0');coupled=journal['schemaVersion']=='1.3.0'
    if dynamic:
        from ac01_dynamic import initialization as dynamic_initialization
        initialization=dynamic_initialization()
        if coupled:
            from ac01_electrical import initialization as electrical_initialization
            initialization=electrical_initialization()
    if journal.get('initialization')!=initialization:raise ValueError('AC01 exact opening lineage required')
    if journal['schemaVersion'] not in ('1.1.0','1.2.0','1.3.0') or len(journal['events'])!=step:raise ValueError('AC01 exact journal prefix required; no command retry')
    for event,row in zip(journal['events'],s['schedule']):
        if (event['operation']!='STEP' or event['payload']['id']!=row['id'] or event['payload']['storagePowerKw']!=row['storagePowerKw']
                or not event['receipt']['applied'] or event['receipt']['replayed']):raise ValueError('AC01 prefix differs from fixed schedule')
    energy=s['parameters']['openingStoredKWh'] if step==0 else s['schedule'][step-1]['expectedStoredKWh']
    if dynamic and step:
        from ac01_dynamic import verify_observation
        if coupled:
            from ac01_electrical import verify_observation
        verify_observation(observation,step-1)
        energy=observation['storedEnergyKWh']
    pcc='6' if step==0 else s['schedule'][step-1]['utilityPccTargetKw']
    if (observation['stateRevision']!='sim.'+str(step) or F(observation['storedEnergyKWh'])!=F(energy)
            or F(observation['power']['rawValue'],1000)!=F(pcc)):
        raise ValueError('AC01 pre-command readback differs')
    return journal


def capture_snapshot(request,store):
    s,sha=load_scenario();step=request['ac01Step'];journal=prefix(store,step,s)
    state=store.state_token()['expectedStateSHA256']
    if request.get('ac01DynamicRamp',False) is not (journal['schemaVersion'] in ('1.2.0','1.3.0')) or request.get('ac01ElectricalCoupling',False) is not (journal['schemaVersion']=='1.3.0'):
        raise ValueError('AC01 held/dynamic mode substitution refused')
    if request['ac01ScenarioSHA256']!=sha or request['journalSHA256']!=journal_sha(journal) or request['stateSHA256']!=state:
        raise ValueError('AC01 request source/state commitment differs')
    return SharedPlantSnapshot.capture(store) if step==0 else CommittedPlantSnapshot.capture(store,expected_journal_sha256=journal_sha(journal),expected_state_sha256=state)

@dataclass(frozen=True)
class _PreparedAC01Dispatch:
    state_sha256:str
    plant_binding:str
    command_id:str
    power:str
    scenario_sha256:str
    step:int
    utility_receipt:dict
    def command(self):return {'id':self.command_id,'storagePowerKw':self.power,'expectedStateSHA256':self.state_sha256}

def prepare_profile(adapter,state,sha,request):
    if type(adapter) is not PreparedProtectedStorageAdapter:raise ValueError('AC01 requires actual prepared protection adapter')
    if type(adapter.relay) is not DurableProtection or adapter.relay.snapshot()['tripLatched']:
        raise ValueError('AC01 persistent protection is missing or tripped')
    s,scenario_sha=load_scenario();step=request['ac01Step'];journal=prefix(adapter.store,step,s)
    if request.get('ac01DynamicRamp',False) is not (journal['schemaVersion'] in ('1.2.0','1.3.0')) or request.get('ac01ElectricalCoupling',False) is not (journal['schemaVersion']=='1.3.0'):
        raise ValueError('AC01 held/dynamic mode substitution refused')
    if (request['ac01ScenarioSHA256']!=scenario_sha or journal_sha(journal)!=sha
            or adapter.store.state_token()['expectedStateSHA256']!=state):raise ValueError('AC01 prepared state/source differs')
    row=s['schedule'][step]
    from ac01_utility_source import UtilityRequestSource
    import time
    try:
        source=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],adapter.identity())
        receipt=source.consume(request['ac01UtilityEvidence'],request['ac01UtilityCertificate'],state,sha,step,int(time.time()*1000))
    except KeyError as error:
        raise ValueError('Authenticated utility request required before preparation') from error
    return _PreparedAC01Dispatch(state,adapter.identity(),row['id'],row['storagePowerKw'],scenario_sha,step,receipt)

def finish(plan,core,grant,request):
    from scoped_simulation_command import ScopedSimulationCommand
    profile=plan['profile'];adapter=plan['adapter'];ledger=plan['ledger']
    gate=ScopedSimulationCommand(core,grant,profile.state_sha256,intent_store=ledger,persistent_adapter=adapter,command_profile=profile)
    result=gate.execute(gate.capability())
    try:gate.execute(gate.capability())
    except ValueError as error:
        if str(error)!='Command capability already consumed':raise
    else:raise ValueError('AC01 gateway replay accepted')
    journal=adapter.store.export();s,_=load_scenario();row=s['schedule'][profile.step];o=adapter.store.observe()
    expected_energy=F(row['expectedStoredKWh'])
    if journal['schemaVersion'] in ('1.2.0','1.3.0'):
        from ac01_dynamic import verify_observation
        if journal['schemaVersion']=='1.3.0':
            from ac01_electrical import verify_observation
        verify_observation(o,profile.step);expected_energy=F(o['storedEnergyKWh'])
    if (journal['events'][:-1]!=plan['before']['events'] or len(journal['events'])!=profile.step+1
            or journal['events'][-1]['payload']!=profile.command() or ledger.inspect()['state']!='ACKNOWLEDGED'
            or F(o['storedEnergyKWh'])!=expected_energy or F(o['power']['rawValue'],1000)!=F(row['utilityPccTargetKw'])
            or gate.adapter_calls!=1 or plan['sequence'][0]!=2 or len(adapter.protection_results)!=2
            or any(not x['allowSimulatedDispatch'] for x in adapter.protection_results)
            or [x['event'] for x in adapter.transaction_audit]!=['BEGIN','CANDIDATE_UPDATED','COMMITTED']
            or len(core.audit)!=5 or any(x['result']!='AGREES' or x['followersVote'] is not False for x in core.audit)):
        raise ValueError('Actual AC01 partial dispatch/ACK/protection readback differs')
    return {'result':'PARTIAL_PROFILE_STEP_PASS','step':profile.step,'command':profile.command(),'commandResult':result,
        'newIntent':ledger.inspect(),'adapterCalls':1,'sensorReads':2,'gatewayReplay':'REFUSED',
        'protectionResults':adapter.protection_results,'protectionTransports':plan['transports'],
        'sourceReadback':plan['source'].inspect(),'relayReadback':adapter.relay.snapshot(),'transactionAudit':adapter.transaction_audit,
        'beforeJournalSHA256':journal_sha(plan['before']),'afterJournalSHA256':journal_sha(journal),
        'utilityRequest':profile.utility_receipt,
        'capabilityMinted':True,'commandDispatched':True,'completeCaseExecuted':False,'domainAdmission':False}

def criterion_report(partial_executed=False):
    s,sha=load_scenario()
    return {'kind':'AC01_CRITERION_BOUND_PARTIAL_PROFILE_NOT_ADMISSION','caseId':'AC01','scenarioSHA256':sha,
        'executionStatus':'BLOCKED_NOT_EXECUTED','completeCaseExecuted':False,'partialProfileExecuted':partial_executed,
        'criteria':[{'id':c['id'],'status':('OBSERVED_PASS_PARTIAL_PROFILE' if partial_executed else 'NOT_EXECUTED') if c['partialExecutionObservation'] else 'BLOCKED_UNQUALIFIED','detail':c['blocker']} for c in s['criteria']],
        'domainAdmission':False,'caseBaselineUpdated':False,'operationallyAuthorized':False,'controlAction':'DENY'}
