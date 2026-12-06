"""Task-owned snapshot binding across separate authenticated synthetic channels."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from durable_storage import ROOT, evaluate, encode
from run_bound_storage_provider import evaluate_received, MUTATIONS
from run_integrated_accounting import worker, provider_read

@dataclass(frozen=True)
class SharedPlantSnapshot:
    serialized: str

    @classmethod
    def capture(cls, store):
        captured=store._operation('STATE_TOKEN')
        journal=captured['journal']
        observation=evaluate(store.run_id,'OBSERVE',journal)['result']
        if journal['schemaVersion'] not in ('1.1.0','1.2.0','1.3.0') or journal['events']:
            raise ValueError('Shared stream requires the initial replay-bound plant')
        return cls._from_capture(store.run_id, captured, observation)

    @classmethod
    def _from_capture(cls, run_id, captured, observation):
        journal=captured['journal']
        raw=bytearray.fromhex(observation['blockHex'])
        nominal=bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
        binding=json.loads((ROOT/'assets/bedes-electrical-binding.json').read_text())
        coupled=observation.get('responseModel')=='TEST_ONLY_RC_ELECTRICAL_COUPLED_SLEW'
        if not coupled:
            for entry in binding['points']:
                for field in ['point','scale']:
                    at=entry[field]['offset']*2;raw[at:at+2]=nominal[at:at+2]
        return cls(encode({'qualificationBlockHex':raw.hex(),
                           'electricalFieldOrigin':'SIMULATED_ELECTRICAL_NETWORK_NOT_PHYSICAL' if coupled else 'PINNED_GENERIC_FIXTURE_NOT_PLANT_DYNAMICS',
                           'runId':run_id,'journalHeadSHA256':journal['headSHA256'],
                           'initialization':journal['initialization'],
                           'stateSHA256':captured['result']['expectedStateSHA256'],
                           'observation':observation}))

    @property
    def body(self): return json.loads(self.serialized)
    @property
    def digest(self): return hashlib.sha256(self.serialized.encode()).hexdigest()

    def verify_meter(self, block_hex):
        if block_hex!=self.body['qualificationBlockHex']:
            raise ValueError('Meter bytes differ from the shared plant snapshot')

    def protection_sample(self, observed_ms):
        b=self.body;o=b['observation']
        pcc=Decimal(o['power']['rawValue'])/1000
        block=bytes.fromhex(b['qualificationBlockHex'])
        binding=json.loads((ROOT/'assets/bedes-electrical-binding.json').read_text())
        def electrical(name):
            entry=next(e for e in binding['points'] if e['point']['definition']['name']==name)
            at=2*entry['point']['offset'];sf_at=2*entry['scale']['offset']
            if block[at:at+2]==b'\x80\x00' or block[sf_at:sf_at+2]==b'\x80\x00':return None
            n=int.from_bytes(block[2*entry['point']['offset']:2*entry['point']['offset']+2],'big',signed=True)
            sf=int.from_bytes(block[2*entry['scale']['offset']:2*entry['scale']['offset']+2],'big',signed=True)
            return str(Decimal(n)*Decimal(10)**sf)
        storage_power=str(Decimal('2')-pcc)
        if 'electricalState' in o:storage_power=str(Decimal(str(o['electricalState']['storagePowerW']))/1000)
        voltage,frequency=electrical('PhV'),electrical('Hz')
        return {'observedAtMs':observed_ms,'stateSHA256':b['stateSHA256'],'quality':'GOOD' if voltage is not None and frequency is not None else 'UNKNOWN',
                'voltageV':voltage,'frequencyHz':frequency,'storedEnergyKWh':o['storedEnergyKWh'],
                'storagePowerKw':storage_power,'pccImportKw':str(pcc),
                'controllerAvailable':True,'communicationsAvailable':True}

    def verify_protection(self, sample):
        expected=self.protection_sample(sample.get('observedAtMs'))
        # Voltage/frequency may report new electrical faults. They are evaluated
        # by the signed source/independent relay, never inferred from W/Wh bytes.
        for key in ['stateSHA256','storedEnergyKWh','storagePowerKw','pccImportKw']:
            if sample.get(key)!=expected[key]:
                raise ValueError('Protection quantity differs from the shared plant snapshot: '+key)

    def verify_journal(self, journal, *, command_id="scoped-ramp-charge"):
        if command_id not in {"scoped-ramp-charge","scoped-recovery-charge"}:raise ValueError("Unknown governed command identity")
        b=self.body
        if journal['runId']!=b['runId'] or journal.get('initialization')!=b['initialization']:
            raise ValueError('Accounting journal differs from shared plant identity/opening')
        events=journal['events']
        if len(events)!=1 or events[0]['operation']!='STEP' or events[0]['previousSHA256']!=b['journalHeadSHA256']:
            raise ValueError('Shared accounting requires the one committed governed transition')
        event=events[0];r=event['receipt']
        if (event['payload']!={'id':command_id,'storagePowerKw':'-1','expectedStateSHA256':b['stateSHA256']}
                or r['applied'] is not True or r['replayed'] is not False
                or r['stateBinding']['matched'] is not True):
            raise ValueError('Shared accounting transition is not the governed ramp')
        if r['meterInterval']['input']['start']['blockHex']!=b['observation']['blockHex']:
            raise ValueError('Accounting start differs from raw plant snapshot')
        if r['meterInterval']['input']['end']['blockHex']!=r['observation']['blockHex']:
            raise ValueError('Accounting endpoint differs from committed readback')


class CommittedPlantSnapshot(SharedPlantSnapshot):
    """Read-only restart observation; caller commitments never grant authority."""
    @classmethod
    def capture(cls, store, *, expected_journal_sha256, expected_state_sha256):
        captured=store._operation('STATE_TOKEN');journal=captured['journal']
        # The Node restore path replays and validates history, not just its hash.
        replay=evaluate(store.run_id,'STATE_TOKEN',journal)
        observation=evaluate(store.run_id,'OBSERVE',journal)
        if (journal['schemaVersion'] not in ('1.1.0','1.2.0','1.3.0') or not journal['events']
                or hashlib.sha256(encode(journal).encode()).hexdigest()!=expected_journal_sha256
                or captured['result']['expectedStateSHA256']!=expected_state_sha256
                or replay!=captured or observation['journal']!=journal):
            raise ValueError('Committed restart snapshot differs from replayed state')
        snapshot=cls._from_capture(store.run_id,captured,observation['result'])
        body=snapshot.body
        body.update({'snapshotKind':'TEST_ONLY_COMMITTED_STATE_RESTART_OBSERVATION',
                     'journalSHA256':expected_journal_sha256,'journalEventCount':len(journal['events']),
                     'controlAction':'DENY','domainAdmission':False})
        result=cls(encode(body))
        if store.export()!=journal:raise ValueError('Plant changed during restart snapshot')
        return result

    def verify_journal(self, journal, **kwargs):
        raise ValueError('Restart observation does not authorize a continuation command')


def project_shared_journal(snapshot,journal,server,client,server_pin,client_pin,*,command_id="scoped-ramp-charge"):
    snapshot.verify_journal(journal,command_id=command_id)
    built=worker('BUILD_INITIALIZED',journal=journal)
    if not built['ok']:raise ValueError(built['error'])
    original=built['input'];before=deepcopy(original)
    payload={'factors':deepcopy(original['carbonLedger']['factors'])};reads=[]
    def acquire(label,data):
        received,trace,body_sha=provider_read(data,server,client,server_pin,client_pin)
        try:result=evaluate_received(original,received)
        except ValueError as error:result={'ok':False,'error':str(error)}
        reads.append({'label':label,'transport':trace,'bodySHA256':body_sha,'result':result})
        return result
    positive=acquire('initial',payload)
    if not positive['ok']:raise ValueError('Shared governed journal factor acquisition refused')
    refusals=[]
    for label,change in MUTATIONS.items():
        changed=deepcopy(payload);change(changed)
        try:result=acquire('negative-'+label,changed)
        except ValueError as error:result={'ok':False,'error':str(error)}
        if result['ok']:raise ValueError('Shared journal factor mutation accepted')
        refusals.append({'name':label,'refused':True,'reason':result.get('error')})
    final=acquire('final',payload)
    if not final['ok'] or final['result']!=positive['result'] or original!=before:
        raise ValueError('Shared factor result/request changed')
    a=final['result']
    def q(value):return Fraction(int(value['numerator']),int(value['denominator']))
    checks={'openingEnergy':q(a['openingStoredKWh'])==Fraction('3.6'),
            'closingEnergy':q(a['lastAppliedStoredKWh'])==Fraction('3.825'),
            'chargeInput':q(a['chargedInputAcKWh'])==Fraction('.25'),
            'conversionLoss':q(a['chargeConversionLossKWh'])==Fraction('.025'),
            'openingCarbon':q(a['openingCarriedGCO2e'])==400,
            'newChargeCarbon':q(a['newChargeAllocatedGCO2e'])==25,
            'closingCarbon':q(a['remainingCarriedGCO2e'])==425,
            'pccImports':q(a['sourceImportAccounting']['importedKWh'])==Fraction('.75'),
            'requestBound':a['sourceImportAccounting']['factorRequestBound'] is True,
            'journalHeadBound':a['journalHeadSHA256']==journal['headSHA256'],
            'noAuthority':a['controlAction']=='DENY' and a['domainAdmission'] is False}
    if not all(checks.values()):raise ValueError('Shared native/accounting Fraction oracle mismatch')
    return {'result':'PASS','snapshotSHA256':snapshot.digest,'checks':checks,'allocation':a,
            'factorRequest':before['factorRequest'],'reads':reads,'factorRefusals':refusals,
            'authenticatedSyntheticFactorChannel':True,'domainAdmission':False,'controlAction':'DENY'}
