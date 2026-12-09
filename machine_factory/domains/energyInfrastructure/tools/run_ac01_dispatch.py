#!/usr/bin/env python3
"""Run a real native AC01 partial profile; unqualified complete-case criteria block."""
import hashlib,json,os,subprocess,sys,time
from fractions import Fraction as F
from pathlib import Path
from ac01_dispatch import load_scenario,oracle,criterion_report,SCENARIO
from authority_bootstrap import AuthorityBootstrap
from build_role_workers import build
from durable_protection import DurableProtection
from durable_storage import ROOT,DurableStorageStore
from fenced_storage_adapter import plant_binding
from pinned_package_fence import source_snapshot
from process_reconciliation import journal_sha
from protection_tls_peer import pair as sensor_pair
from restarted_owner_qualification import spawn_owner,wait_workers_dead
from run_authenticated_joint import arguments,check_work,check_followers
from run_sunspec_peer_probe import module,environment,context,pin
from shared_plant_stream import CommittedPlantSnapshot
from signed_protection_source import SignedProtectionSource
from simulator_evidence import sign
from writer_authority import WriterAuthority
from run_voter_core_parity import manifest,output
from command_intent_store import CommandIntentStore
from ac01_utility_source import UtilityRequestSource, statement as utility_statement
from utility_tls_peer import pair as utility_pair

def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def fraction(value):return {'numerator':value.numerator,'denominator':value.denominator}

def meter(observation):
    """Independent big-endian read of selected pinned model fields, no JS decoder."""
    raw=bytes.fromhex(observation['blockHex'])
    profile=json.loads((ROOT/'assets/sunspec-power-profile.json').read_text());p=next(x for x in profile['models'] if x['modelId']==203)
    energy=json.loads((ROOT/'assets/meter-energy-profile.json').read_text())
    if len(raw)!=p['registerCount']*2 or int.from_bytes(raw[:2],'big')!=203 or int.from_bytes(raw[2:4],'big')!=p['registerCount']-2:raise ValueError('AC01 meter frame differs')
    word=lambda at,signed=False:int.from_bytes(raw[at*2:at*2+2],'big',signed=signed)
    watts,scale=word(p['powerOffset'],True),word(p['scaleOffset'],True)
    sf=word(energy['points']['TotWh_SF']['offset'],True)
    if watts==-32768 or not -10<=scale<=10 or not -10<=sf<=10:raise ValueError('AC01 unknown or excessive meter scale')
    power=watts*F(10)**scale/1000
    def counter(name):
        at=energy['points'][name]['offset']*2
        value=int.from_bytes(raw[at:at+4],'big')
        if value==0:raise ValueError('AC01 unknown accumulated meter value')
        return value*F(10)**sf/1000
    return {'pccKw':power,'importedKWh':counter('TotWhImp'),'exportedKWh':counter('TotWhExp')}

def trip_after_workers_stop(plant,relay,owners,work,pki,tls):
    for owner in owners:wait_workers_dead(owner['workerPids'])
    before=plant.export();before_relay=relay.snapshot()
    coupled=before['schemaVersion']=='1.3.0'
    if coupled:
        plant._operation('ELECTRICAL_FAULT',{'durationMs':100,'gridHz':61})
        sensor_journal=plant.export()
    else:sensor_journal=before
    if before_relay['position']!='CLOSED' or before_relay['tripLatched']:raise ValueError('AC01 pre-trip relay not healthy')
    snap=CommittedPlantSnapshot.capture(plant,expected_journal_sha256=journal_sha(sensor_journal),expected_state_sha256=plant.state_token()['expectedStateSHA256'])
    sensor,collector=pki.paths('ac01-sensor'),pki.paths('ac01-collector');sp,cp=pin(sensor['cert']),pin(collector['cert'])
    source=SignedProtectionSource.create(work/'loss-source',sp,plant_binding(plant),'ac01.independent.trip')
    clock=lambda:int(time.time()*1000)
    def producer():
        sample=snap.protection_sample(clock());sample.update({'controllerAvailable':False,'communicationsAvailable':False})
        if not coupled:sample['frequencyHz']='61'
        body={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE','plantBindingSHA256':plant_binding(plant),
            'epoch':'ac01.independent.trip','sequence':1,'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],
            'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':10,'sample':sample}
        return sign(body,sensor['key'])
    received,served=sensor_pair(context(tls,sensor,True),context(tls,collector),sp,cp,producer)
    accepted=source.accept(received['evidence'],Path(sensor['cert']).read_text(),clock())
    result=relay.evaluate(accepted,{'id':'ac01.independent.trip.denied','storagePowerKw':'0','expectedStateSHA256':snap.body['stateSHA256']},clock())
    reopened=DurableProtection(work/'relay',plant_binding(plant)).snapshot()
    electrical_trip=None
    if coupled:
        electrical_trip=plant._operation('ELECTRICAL_TRIP',{'relaySnapshotSHA256':hashlib.sha256(json.dumps(reopened,sort_keys=True).encode()).hexdigest(),'stuckClosed':False})['result']
        if electrical_trip['final']['pccPowerW']!=0 or electrical_trip['final']['pccPosition']!='OPEN':raise ValueError('Electrical PCC isolation failed')
    if (result['allowSimulatedDispatch'] or 'FREQUENCY_OUT_OF_RANGE' not in reopened['tripReasons'] or reopened['position']!='OPEN'
            or not served['readServed'] or served['writeApplied'] or (not coupled and plant.export()!=before)):raise ValueError('AC01 independent relay loss/trip observation differs')
    return {'result':'PARTIAL_RELAY_OBSERVATION_PASS','workersStopped':True,'controllerLossDeclaration':'SIMULATED_CONTROL_PATH_UNAVAILABLE; protection channel remains separate',
        'transport':{'client':received['transport'],'server':served['transport']},'beforeRelay':before_relay,'relay':reopened,'source':source.inspect(),
        'commandsAfterTrip':0,'electricalActuationOrServiceContinuityInferred':False,'plantUnchanged':not coupled,
        'modeledElectricalTrip':electrical_trip,'faultReadback':snap.body['observation'] if coupled else None,
        'physicalActuationPerformed':False}

def execute(args):
    dynamic=getattr(args,'dynamic_ramp',False);coupled=getattr(args,'electrical_coupling',False);operating=getattr(args,'operating_service',False)
    if (coupled and not dynamic) or (operating and not coupled):raise ValueError('Operating service requires explicit coupled dynamic mode')
    r01=getattr(args,'r01_boundaries',False)
    if r01 and not (dynamic and coupled and operating):raise ValueError('R01 boundaries require the selected coupled operating path')
    r01_refusals=[]
    s,sha=load_scenario();check_work(args);work=args.work_dir;work.mkdir(mode=0o700);pins=source_snapshot()
    preflight=criterion_report();preflight.update({'nativeWorkersStarted':0,'adapterCalls':0});write(work/'preflight.json',preflight)
    repositories={'cpp':args.cpp_root,'lsp':args.lsp_root,'scala':args.scala_root}
    source_before={name:manifest(path) for name,path in repositories.items()}
    try:
        commands,provenance=build(args,work/'build')
        pki=module('ac01_pki',args.ci_root/'scripts/lib/re_pki.py');tls=module('ac01_tls',args.localai_root/'services/api/core/lane_tls.py')
        with environment({'RE_PKI_DIR':str(work/'pki')}):
            pki.init()
            for name,role in [('meter','server'),('projection','server'),('native-owner','server'),('ac01-utility','server'),('ac01-utility-client','client'),('ac01-sensor','server'),('ac01-collector','client'),('lsp','client'),('scala','client'),('rust','client'),('go','client')]:
                pki.issue(name,role,[],['127.0.0.1'] if role=='server' else [],None)
            authority=WriterAuthority.create_test_only(work/'authority');boot=work/'bootstrap.json';bootsha=AuthorityBootstrap.provision_test_only(boot,authority)
            opening=ROOT/'assets/storage-device-opening-profile.json'
            selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',
                'profilePath':'assets/storage-device-opening-profile.json','profileSHA256':hashlib.sha256(opening.read_bytes()).hexdigest()}
            if dynamic:
                from ac01_dynamic import initialization,expectations
                selector=initialization()
            if coupled:
                from ac01_electrical import initialization,expectations
                selector=initialization()
            plant=DurableStorageStore.create(work/'plant','ac01.native.utility',selector)
            relay=DurableProtection.create(work/'relay',plant_binding(plant));baseline=meter(plant.observe());expected=oracle(s);owners=[];observations=[]
            if dynamic:expected=expectations()
            if operating:
                from operating_service import create as create_service
                create_service(work/'operating-service',plant_binding(plant))
            utility,consumer=pki.paths('ac01-utility'),pki.paths('ac01-utility-client')
            utility_pin,consumer_pin=pin(utility['cert']),pin(consumer['cert'])
            utility_source=UtilityRequestSource.create(work/'utility-source',utility_pin,plant_binding(plant))
            for step in range(5):
                if relay.snapshot()['tripLatched']:raise ValueError('No AC01 command may follow an independent trip')
                body=utility_statement(plant_binding(plant),plant.state_token()['expectedStateSHA256'],journal_sha(plant.export()),step,int(time.time()*1000))
                utility_read,utility_served=utility_pair(context(tls,utility,True),context(tls,consumer),utility_pin,consumer_pin,lambda:sign(body,utility['key']))
                if not utility_served['readServed'] or utility_served['writeApplied']:raise ValueError('Utility service read differs')
                request={'directory':str(work/('owner-'+str(step))),'plantDirectory':str(work/'plant'),'runId':plant.run_id,
                    'journalSHA256':journal_sha(plant.export()),'stateSHA256':plant.state_token()['expectedStateSHA256'],
                    'bootstrapPath':str(boot),'bootstrapSHA256':bootsha,'authorityDirectory':str(work/'authority'),
                    'pkiDirectory':str(work/'pki'),'commands':commands,'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),
                    'localaiRoot':str(args.localai_root),'epoch':'ac01.dispatch.'+str(step),'die':False,'continuationStage':'ac01-dispatch',
                    'ac01Step':step,'ac01ScenarioSHA256':sha,'ac01RelayDirectory':str(work/'relay'),'ac01DynamicRamp':dynamic,
                    'ac01ElectricalCoupling':coupled,'ac01OperatingService':operating,'ac01OperatingServiceDirectory':str(work/'operating-service'),
                    'ac01UtilityDirectory':str(work/'utility-source'),'ac01UtilitySignerSHA256':utility_pin,
                    'ac01UtilityCertificate':Path(utility['cert']).read_text(),'ac01UtilityEvidence':utility_read['evidence']}
                if r01:
                    from r01_native_refusals import probe
                    r01_refusals.extend(probe(request,plant,relay,utility,consumer,tls))
                    write(work/'r01-boundary-progress.json',{'refusals':r01_refusals,'completeCaseExecuted':False,'domainAdmission':False})
                    # No command has been issued: create a current utility statement
                    # after the pre-native probes, without reusing/renewing a grant.
                    body=utility_statement(plant_binding(plant),plant.state_token()['expectedStateSHA256'],journal_sha(plant.export()),step,int(time.time()*1000))
                    utility_read,utility_served=utility_pair(context(tls,utility,True),context(tls,consumer),utility_pin,consumer_pin,lambda:sign(body,utility['key']))
                    if not utility_served['readServed'] or utility_served['writeApplied']:raise ValueError('Current utility exchange differs')
                    request['ac01UtilityEvidence']=utility_read['evidence']
                owner=spawn_owner(request);owners.append(owner);proof=owner['continuation']
                if proof['result']!='PARTIAL_PROFILE_STEP_PASS' or len(owner['trace'])!=25:raise ValueError('AC01 actual native trace missing')
                authority.revoke(owner['enrollmentId'])
                actual=plant.observe();decoded=meter(actual);target=expected[step]
                stored=F(actual['storedEnergyKWh']);imported=target['importedKWh'];exported=target['exportedKWh']
                if dynamic:
                    from ac01_dynamic import q,floor_to
                    stored=q(actual['exactDynamicState']['storedEnergyKWh'])
                    imported=floor_to(imported,100000);exported=floor_to(exported,100000)
                    if coupled:
                        from ac01_electrical import quantize_raw
                        imported=F(quantize_raw(float(target['importedKWh'])*100000),100000);exported=F(quantize_raw(float(target['exportedKWh'])*100000),100000)
                checks={'storedEnergy':stored==target['storedKWh'],'pccTarget':decoded['pccKw']==target['pccKw'],
                    'importCounter':decoded['importedKWh']-baseline['importedKWh']==imported,
                    'exportCounter':decoded['exportedKWh']-baseline['exportedKWh']==exported,
                    'importExportLimits':-2<=decoded['pccKw']<=6,'reserveCapacity':3<=F(actual['storedEnergyKWh'])<=10,
                    'journalPrefix':len(plant.export()['events'])==step+1,'ownerRetired':not authority.is_active(owner['enrollmentId'],owner['scope']),
                    'utilityConsumed':utility_source.inspect()['nextStep']==step+1 and proof['utilityRequest']==utility_source.inspect()['lastReceipt']}
                if not all(checks.values()):raise ValueError('AC01 independent meter/energy oracle mismatch')
                observations.append({'step':step,'checks':checks,'command':proof['command'],
                    'meter':{k:fraction(v) for k,v in decoded.items()},'observation':actual,'writerRevision':owner['writerRevision'],
                    'utilityRequest':proof['utilityRequest'],'utilityTransport':{'client':utility_read['transport'],'server':utility_served['transport']}})
            for owner in owners:
                if CommandIntentStore(Path(owner['ledgerDirectory']),owner['writerRevision']).inspect()!=owner['intent']:
                    raise ValueError('AC01 durable ACK changed after worker close')
            dynamic_report=None
            if dynamic:
                from ac01_dynamic import verify_journal
                if coupled:
                    from ac01_electrical import verify_journal
                dynamic_report=verify_journal(plant.export())
            loss=trip_after_workers_stop(plant,relay,owners,work,pki,tls)
            service_report=None
            if operating:
                from operating_service import inspect as inspect_service
                service_report=inspect_service(work/'operating-service')
                if len(service_report)!=5 or any(x['stage']!='RETIRED' for x in service_report):raise ValueError('Operating Source/action lifecycle incomplete')
            if len({o['writerRevision'] for o in owners})!=5 or len({o['scope']['inboxId'] for o in owners})!=5:raise ValueError('AC01 fresh scopes reused')
            check_followers(args,provenance)
            for name,path in repositories.items():
                if (manifest(path)!=source_before[name] or output(['git','-C',str(path),'rev-parse','HEAD'])!=provenance['voters']['gatePrerequisite']['voterCommits'][name]):
                    raise ValueError('AC01 voter sources changed')
            if source_snapshot()!=pins:raise ValueError('AC01 sources changed during execution')
            report=criterion_report(True);report.update({'partialExecutionStatus':'EXECUTED_PASS','observations':observations,
                'dynamicRampExecuted':dynamic,'dynamicRamp':dynamic_report,'electricalCouplingExecuted':coupled,
                'operatingServiceExecuted':operating,'operatingService':service_report,
                'nativeBuild':provenance,'independentProtection':loss,'journalSHA256':journal_sha(plant.export()),
                'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
                'adapterCalls':5,'nativeWorkersStarted':20,'inProcessCppCores':5,'freshCommandOwnerScopes':5,'followersVote':False,
                'completeAcceptancePassesAdded':0,'caseBaselineUpdated':False})
            if dynamic:
                for c in report['criteria']:
                    if c['id']=='AC01_RAMP':
                        c['detail']='Actual durable dynamic dispatch and independent oracles observed; engineering approval of response/settling assumptions and tolerances is pending.'
                    if coupled and c['id']=='AC01_ELECTRICAL':c['detail']='Actual reduced RMS RC network, meter and breaker coupling observed; engineering fidelity review remains pending.'
                    if operating and c['id']=='AC01_SERVICE':c['detail']='Actual operating-candidate Source/action/utility lifecycle observed; production/corpus admission and independent review remain separate.'
            if r01:
                if len(r01_refusals)!=19 or any(row['result']!='PASS' for row in r01_refusals):raise ValueError('R01 selected-gate refusal coverage incomplete')
                report['r01BoundaryRefusals']=r01_refusals
                report['r01ConditionDisposition']='OPEN_REQUIRES_ACCOUNTABLE_REVIEW_OF_EXACT_NOMINAL_SCOPE'
            write(work/'ac01-partial-result.json',report);return report
    except BaseException as error:
        write(work/'ac01-partial-failure.json',{'result':'PARTIAL_EXECUTION_FAILED','errorType':type(error).__name__,
            'error':str(error),'completeCaseExecuted':False,'domainAdmission':False,'commandRetried':False})
        raise

def main():
    if sys.argv[1:]==['--preflight']:
        result=criterion_report();result.update({'nativeWorkersStarted':0,'adapterCalls':0});print(json.dumps(result,indent=2));return 2
    parser=arguments();parser.add_argument('--run-partial',action='store_true',required=True)
    parser.add_argument('--dynamic-ramp',action='store_true');parser.add_argument('--r01-boundaries',action='store_true')
    parser.add_argument('--electrical-coupling',action='store_true');parser.add_argument('--operating-service',action='store_true')
    result=execute(parser.parse_args());print(json.dumps({'partialExecutionStatus':result['partialExecutionStatus'],'executionStatus':result['executionStatus'],'completeCaseExecuted':False,'domainAdmission':False}))
    return 2 # Full case remains blocked; partial success cannot be a release PASS.
if __name__=='__main__':raise SystemExit(main())
