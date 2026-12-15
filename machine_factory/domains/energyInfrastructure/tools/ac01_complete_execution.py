"""Actual fresh complete nominal observations; final qualification is a separate validator.

The compilation recipes retain their historical labels. Fresh decisions are
performed by CompleteNativeGroup with every current voter, not by that metadata.
The legacy partial runner and its reporter remain unchanged.
"""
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

from ac01_complete_native import PROFILE
from run_ac01_dispatch import meter,fraction,trip_after_workers_stop

def write(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n');path.chmod(0o600)

def execute_native(args, admission, guard):
    dynamic=coupled=operating=True
    if (coupled and not dynamic) or (operating and not coupled):raise ValueError('Operating service requires explicit coupled dynamic mode')
    s,sha=load_scenario();check_work(args);work=args.work_dir;work.mkdir(mode=0o700);pins=source_snapshot()
    guard();write(work/'preflight.json',{'kind':'ADMITTED_COMPLETE_NOMINAL_EXECUTION','admission':admission})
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
                guard()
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
                request.update(completeVotingProfile=PROFILE,completeReviewExpiresAtMs=admission['expiresAtMs'])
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
                observations.append({'utilityState':utility_source.inspect(),'utilityEnvelope':utility_read['evidence'],'utilityCertificatePEM':Path(utility['cert']).read_text(),'step':step,'checks':checks,'command':proof['command'],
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
            dispatch_journal=plant.export()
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
            guard()
            report={'kind':'AC01_COMPLETE_NATIVE_OBSERVATION_BUNDLE','profile':PROFILE,
                'observations':observations,'owners':owners,'dispatchJournal':dispatch_journal,
                'finalJournal':plant.export(),'dynamicRamp':dynamic_report,'operatingService':service_report,
                'buildRecipeMetadata':provenance,'independentProtection':loss,
                'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
                'admission':admission,'utilityConsumerSHA256':consumer_pin,'adapterCalls':5,'freshCommandOwnerScopes':5,
                'completeCaseExecuted':False,'caseBaselineUpdated':False,'domainAdmission':False}
            write(work/'ac01-complete-native-observations.json',report);return report
    except BaseException as error:
        write(work/'ac01-complete-native-failure.json',{'result':'COMPLETE_NATIVE_EXECUTION_FAILED','errorType':type(error).__name__,
            'error':str(error),'completeCaseExecuted':False,'domainAdmission':False,'commandRetried':False})
        raise
