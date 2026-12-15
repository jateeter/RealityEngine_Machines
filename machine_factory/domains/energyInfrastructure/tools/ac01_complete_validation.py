"""Independent expected/observed joins over actual private stores, never admission."""
import base64
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import ssl
import subprocess
import tempfile
from copy import deepcopy
from ac01_dispatch import CRITERIA, load_scenario
from ac01_complete_native import PROFILE, voting_set
from ac01_complete_review import digest
from ac01_electrical import verify_journal, verify_observation, expectations
from ac01_ramp import verify_trace
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_storage import ROOT, DurableStorageStore
from durable_protection import DurableProtection
from fenced_storage_adapter import plant_binding
from native_observation_fanout import RequiredNativeFanout
from operating_service import inspect as inspect_service, contract as service_contract
from process_reconciliation import journal_sha
from restarted_owner_qualification import wait_workers_dead
from review_ac01_r05 import assess as protection_oracle
from simulator_evidence import encoded
from writer_authority import WriterAuthority


def validate_votes(owner, names):
    if (owner.get('votingProfile') != PROFILE or owner.get('voters') != list(names)
            or owner.get('followers') != [] or 'followersVote' in owner
            or len(owner['audit']) != 5 or len(owner['trace']) != 25):
        raise ValueError('Fresh five-voter decision/trace coverage required')
    if [e['method'] for e in owner['audit']] != ['attempt_simulation', 'deliver', 'attempt_simulation', 'attempt_simulation', 'attempt_simulation']:
        raise ValueError('Original cold/delivery/command decision order differs')
    if ([r['sequence'] for r in owner['trace']] != list(range(1, 26))
            or any(b['startedMonotonicNs'] < a['finishedMonotonicNs'] for a, b in zip(owner['trace'], owner['trace'][1:]))):
        raise ValueError('Original native trace order/clock differs')
    for index, event in enumerate(owner['audit']):
        if (event.get('profile') != PROFILE or event.get('voters') != list(names)
                or event.get('followers') != [] or event['result'] != 'AGREES'
                or set(event['memberResults']) != set(names)):
            raise ValueError('Incomplete/disagreeing native decision')
        values = [RequiredNativeFanout.validate(event['memberResults'][name]) for name in names]
        if any(v != values[0] for v in values):raise ValueError('Native voter disagrees')
        trace = owner['trace'][index*5:index*5+5]
        if [x['member'] for x in trace] != list(names):raise ValueError('Native trace member coverage differs')
        for row, value in zip(trace, values):
            if row['method'] != event['method'] or row['result'] != value or row['finishedMonotonicNs'] < row['startedMonotonicNs']:
                raise ValueError('Native trace/audit/time join differs')


def verify_utility(envelope, certificate, receipt, step, event, openssl, journal):
    from ac01_utility_source import statement
    body = envelope['statement']
    prefix = deepcopy(journal);prefix['events'] = journal['events'][:step]
    prefix['headSHA256'] = event['previousSHA256']
    expected = statement(body['plantBindingSHA256'], event['payload']['expectedStateSHA256'],
                         journal_sha(prefix), step, body['issuedAtMs'])
    if (set(envelope) != {'statement', 'signature'} or body != receipt['statement']
            or body != expected
            or receipt['requestSHA256'] != hashlib.sha256(encoded(envelope)).hexdigest()
            or receipt['step'] != step or body['step'] != step
            or body['commandId'] != event['payload']['id']
            or body['storagePowerKw'] != event['payload']['storagePowerKw']
            or body['stateSHA256'] != event['payload']['expectedStateSHA256']):
        raise ValueError('Exact signed utility/command join required')
    if hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest() != receipt['signerSHA256']:
        raise ValueError('Original utility signer differs')
    with tempfile.TemporaryDirectory(prefix='ac01-complete-utility-') as directory:
        p = Path(directory);(p/'certificate').write_text(certificate)
        public = subprocess.run([str(openssl), 'x509', '-in', str(p/'certificate'), '-pubkey', '-noout'], check=True, capture_output=True).stdout
        (p/'public').write_bytes(public);(p/'body').write_bytes(encoded(body))
        (p/'signature').write_bytes(base64.b64decode(envelope['signature'], validate=True))
        verified = subprocess.run([str(openssl), 'dgst', '-sha384', '-verify', str(p/'public'),
                                   '-signature', str(p/'signature'), str(p/'body')], capture_output=True)
        if verified.returncode:raise ValueError('Utility signature failed independent verification')


def criterion_results(admission):
    if type(admission.get('qualificationFixture')) is not bool:
        raise ValueError('Explicit authenticated review classification required')
    fixture = admission['qualificationFixture']
    return [{'id': name, 'status': ('FIXTURE_REVIEW_ONLY_NOT_APPROVED' if name=='PRE03' else 'OBSERVED_PASS_FIXTURE_REHEARSAL')
             if fixture else 'OBSERVED_PASS_REVIEWED_SIMULATION'} for name in CRITERIA]


def validate_trip(trip, oracle):
    final = trip['final'];readings = trip['readings']
    if (trip['physicalOperationPerformed'] is not False or trip['serviceContinuityInferred'] is not False
            or final['elapsedMs'] != 1000 or final['criticalServedW'] != 0
            or final['frequencyHz'] is not None or final['storagePowerW'] != 0
            or abs(final['unservedEnergyWh']-oracle['totalUnservedEnergyWhAtWindowEnd']) > 1e-9
            or [r['elapsedMs'] for r in readings] != [0, 5, *range(10, 1001, 10)]):
        raise ValueError('Reviewed protection/service-loss observation differs')
    cutoff = oracle['discreteCutoffAfterTripMs']
    for row in readings:
        if row['elapsedMs'] >= 5 and (row['effectiveIsolation'] != 'OPEN' or row['pccPowerW'] != 0 or row['frequencyHz'] is not None):
            raise ValueError('Post-isolation electrical readback differs')
        if row['criticalServedW'] != (2000 if row['elapsedMs'] < cutoff else 0):
            raise ValueError('Critical service lifetime differs from reviewed finite support')


def validate_native_bundle(bundle, args, admission, *, openssl):
    if (bundle['kind'] != 'AC01_COMPLETE_NATIVE_OBSERVATION_BUNDLE' or bundle['profile'] != PROFILE
            or bundle['admission'] != admission or bundle['sourceManifestSHA256'] != hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()):
        raise ValueError('Wrong execution bundle, review or source manifest')
    names = voting_set(args.ci_root);work = Path(args.work_dir).resolve(strict=True)
    owners, observations = bundle['owners'], bundle['observations']
    if len(owners) != 5 or len(observations) != 5 or len({o['writerRevision'] for o in owners}) != 5:
        raise ValueError('Five distinct actual command owner scopes required')
    plant = DurableStorageStore(work/'plant', 'ac01.native.utility')
    final = plant.export();journal = bundle['dispatchJournal'];events = journal['events']
    if (final != bundle['finalJournal'] or len(final['events']) != 7 or len(events) != 5
            or final['events'][:5] != events
            or [e['operation'] for e in final['events'][5:]] != ['ELECTRICAL_FREQUENCY_STEP', 'PCC_PROTECTION_TRIP']):
        raise ValueError('Actual plant dispatch/fault/trip journal coverage differs')
    electrical = verify_journal(journal)
    intervals = [e['receipt']['rampTrace'] for e in events]
    last = intervals[-1]['samples'][-1]
    totals = {k: last[k] for k in ('importedKWh', 'exportedKWh', 'chargedInputKWh', 'dischargedOutputKWh', 'conversionLossKWh')}
    totals['closingStoredKWh'] = last['storedEnergyKWh']
    ramp = verify_trace({'kind': 'TEST_ONLY_AC01_TIME_DOMAIN_RAMP_TRACE', 'simulationOnly': True,
                         'operationallyAuthorized': False, 'completeCaseExecuted': False,
                         'domainAdmission': False, 'controlAction': 'DENY', 'intervals': intervals, 'totals': totals})
    bootstrap = work/'bootstrap.json'
    boot = AuthorityBootstrap(bootstrap, hashlib.sha256(bootstrap.read_bytes()).hexdigest(), work/'authority')
    authority = WriterAuthority(work/'authority', boot.authority_id)
    service = inspect_service(work/'operating-service')
    if service != bundle['operatingService'] or len(service) != 5:
        raise ValueError('Actual service store differs')
    services = {r['scope']: r for r in service}
    scenario, scenario_sha = load_scenario()
    for step, (owner, observed, event) in enumerate(zip(owners, observations, events)):
        owner_path = work/('owner-'+str(step))/'result.json'
        if json.loads(owner_path.read_text()) != owner:raise ValueError('Original owner artifact differs')
        validate_votes(owner, names);wait_workers_dead(owner['workerPids'])
        if authority.is_active(owner['enrollmentId'], owner['scope']):raise ValueError('Old operating authority not revoked')
        ledger = CommandIntentStore(work/('owner-'+str(step))/'intent', owner['writerRevision'])
        if (ledger.inspect() != owner['intent'] or ledger.inspect()['state'] != 'ACKNOWLEDGED'
                or ledger.command() != {'plantBindingSHA256': plant_binding(plant), 'command': event['payload']}
                or event['payload']['id'] != scenario['schedule'][step]['id']
                or event['payload']['storagePowerKw'] != scenario['schedule'][step]['storagePowerKw']
                or event['operation'] != 'STEP' or not event['receipt']['applied'] or event['receipt']['replayed']):
            raise ValueError('Actual command/intent/journal readback differs')
        if (observed['step'] != step or observed['command'] != event['payload']
                or observed['observation'] != event['receipt']['observation']):
            raise ValueError('Actual ordered observation differs')
        verify_observation(observed['observation'], step)
        utility = observed['utilityRequest']
        state = observed['utilityState']
        if (state['nextStep'] != step+1 or state['lastReceipt'] != utility
                or not 0 <= state['lastEvaluationMs']-utility['statement']['issuedAtMs'] <= 120000):
            raise ValueError('Actual utility replay cursor/age differs')
        verify_utility(observed['utilityEnvelope'], observed['utilityCertificatePEM'], utility, step, event, openssl, journal)
        if utility['statement']['scenarioSHA256'] != scenario_sha or utility['statement']['plantBindingSHA256'] != plant_binding(plant):
            raise ValueError('Signed utility scenario/plant differs')
        lifecycle = services[owner['writerRevision']];history = lifecycle['events']
        if (lifecycle['stage'] != 'RETIRED' or [r['event'] for r in history] !=
                ['NATIVE_SOURCE_PROVISIONED', 'GOVERNED_ACTION_PENDING', 'ACTUAL_ACTION_ACKNOWLEDGED', 'ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED']
                or history[1]['command'] != event['payload']
                or history[1]['utilityRequestSHA256'] != utility['requestSHA256']
                or history[2]['intent'] != ledger.inspect()
                or history[2]['observation'] != observed['observation']
                or history[3]['expired']['source']['active'] is not False
                or history[3]['expiredNativeAttempt']['simulationInvoked'] is not False
                or history[3]['retired']['registered'] is not False
                or history[0]['readback']['sourceId'] != service_contract()[0]['nativeSourcePrefix']+owner['writerRevision'][:12]):
            raise ValueError('Exact operating Source/action/utility/ACK/retirement joins required')
        if any(observed['utilityTransport'][side]['tlsVersion'] != 'TLSv1.3' for side in ('client', 'server')):
            raise ValueError('Actual authenticated utility transport required')
        if (observed['utilityTransport']['client']['peerCertificateSHA256'] != utility['signerSHA256']
                or observed['utilityTransport']['server']['peerCertificateSHA256'] != bundle['utilityConsumerSHA256']):
            raise ValueError('Original bilateral utility identities differ')
    from ac01_utility_source import UtilityRequestSource
    actual_utility = UtilityRequestSource(work/'utility-source', observations[-1]['utilityRequest']['signerSHA256'], plant_binding(plant)).inspect()
    if actual_utility != observations[-1]['utilityState']:
        raise ValueError('Original utility replay store differs')
    relay = DurableProtection(work/'relay', plant_binding(plant)).snapshot()
    loss = bundle['independentProtection'];trip = loss['modeledElectricalTrip']
    if (relay != loss['relay'] or relay['position'] != 'OPEN' or relay['tripLatched'] is not True
            or 'FREQUENCY_OUT_OF_RANGE' not in relay['tripReasons'] or loss['commandsAfterTrip'] != 0
            or trip['final']['pccPowerW'] != 0 or trip['final']['pccPosition'] != 'OPEN'):
        raise ValueError('Actual independent trip/HOLD/isolation differs')
    # R05's distinct analytical service oracle is evaluated against measured trip
    # fields below; never infer uninterrupted service from an open contact.
    if final['events'][-1]['receipt'] != trip:
        raise ValueError('Protection trip is not the actual committed plant receipt')
    protection = protection_oracle(ROOT)
    validate_trip(trip, protection)
    return {'kind': 'AC01_COMPLETE_CRITERION_VALIDATION', 'criteria': criterion_results(admission),
            'independentElectricalChecks': electrical['independentElectricalChecks'],
            'independentRampNumericChecks': ramp['independentNumericChecks'],
            'protectionOracle': protection, 'voters': list(names), 'followers': [],
            'deployedQuorumQualified': False, 'commandRetried': False, 'carbonIntensity': None,
            'independentCertification': False, 'domainAdmission': False}
