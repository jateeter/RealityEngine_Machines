"""TEST_ONLY discrete lifecycle: intents are never breaker operation/readback proof."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from independent_protection import decimal
ROOT=Path(__file__).resolve().parents[1]
FIELDS=set('sequence observedAtMs clockUncertaintyMs quality breaker gridAvailable gridFormingReady storedEnergyKWh voltageV frequencyHz phaseAngleDeg frequencyDeltaHz voltageDeltaV criticalServiceKw localControllerAvailable protectionTripped aiAvailable networkAvailable utilityPermission'.split())
BOOLS='gridAvailable gridFormingReady localControllerAvailable protectionTripped aiAvailable networkAvailable utilityPermission'.split()


class MicrogridLifecycle:
    def __init__(self):
        data=(ROOT/'assets/generic-lifecycle-envelope.json').read_bytes();self.envelope=json.loads(data)
        protection=(ROOT/'assets/generic-protection-profile.json').read_bytes()
        if hashlib.sha256(protection).hexdigest()!=self.envelope['protectionProfileSHA256']:raise ValueError('Lifecycle protection source changed')
        self.limits=json.loads(protection);self.pin=hashlib.sha256(data).hexdigest()
        self.mode='DISCONNECTED';self.target=None;self.sync_since=None;self.last_time=-1;self.last_observed=-1;self.sequence=-1;self.close_requested_at=None

    def _result(self,intent,reason):
        return {'kind':'TEST_ONLY_LIFECYCLE_INTENT','mode':self.mode,'breakerIntent':intent,'reason':reason,'envelopeSHA256':self.pin,'blackStartSupported':False,'hardwareOperationPerformed':False,'independentProtectionIntegrated':False,'controlAction':'DENY','fullAcceptanceCasesRun':0}

    def advance(self,sample,now,request='OBSERVE'):
        if request not in {'OBSERVE','REQUEST_ISLAND','REQUEST_RECONNECT','REQUEST_BLACK_START'}:raise ValueError('Unsupported lifecycle request')
        if type(now) is not int or not 0<=now<=2**53-1 or now<=self.last_time:raise ValueError('Strict monotonic lifecycle evaluation required')
        self.last_time=now
        if not isinstance(sample,dict) or set(sample)!=FIELDS:raise ValueError('Unsupported lifecycle observation')
        if any(type(sample[k]) is not bool for k in BOOLS) or sample['breaker'] not in {'OPEN','CLOSED'} or sample['quality'] not in {'GOOD','UNKNOWN'}:raise ValueError('Malformed lifecycle state')
        for k in ['sequence','observedAtMs','clockUncertaintyMs']:
            if type(sample[k]) is not int or not 0<=sample[k]<=2**53-1:raise ValueError('Invalid lifecycle observation clock/sequence')
        p={k:v['value'] for k,v in self.envelope['parameters'].items()}
        fresh=(sample['sequence']>self.sequence and sample['observedAtMs']>self.last_observed and 0<=now-sample['observedAtMs']<=p['maxSampleAgeMs'] and sample['clockUncertaintyMs']<=p['maxClockUncertaintyMs'] and sample['quality']=='GOOD')
        gap=sample['observedAtMs']-self.last_observed if self.last_observed>=0 else None
        if fresh:self.sequence=sample['sequence'];self.last_observed=sample['observedAtMs']
        if not fresh:
            self.sync_since=None;self.mode='TRIPPED' if self.mode=='TRIPPED' else 'SAFE_OPEN_PENDING';self.target=None
            return self._result('OPEN','UNTRUSTED_OR_REPLAYED_OBSERVATION')
        values={k:decimal(sample[k]) for k in ['storedEnergyKWh','voltageV','frequencyHz','phaseAngleDeg','frequencyDeltaHz','voltageDeltaV','criticalServiceKw']}
        electrical=(decimal(self.limits['minVoltageV'])<=values['voltageV']<=decimal(self.limits['maxVoltageV']) and decimal(self.limits['minFrequencyHz'])<=values['frequencyHz']<=decimal(self.limits['maxFrequencyHz']) and 0<=values['storedEnergyKWh']<=decimal(self.limits['capacityKWh']))
        if self.mode=='TRIPPED' or sample['protectionTripped'] or not electrical:
            self.mode='TRIPPED';self.sync_since=None;self.target=None
            return self._result('OPEN','LATCHED_LOCAL_PROTECTION')
        if not sample['localControllerAvailable']:
            self.mode='SAFE_OPEN_PENDING';self.sync_since=None;self.target=None
            return self._result('OPEN','LOCAL_CONTROLLER_UNAVAILABLE')
        if request=='REQUEST_BLACK_START':
            self.sync_since=None
            if self.mode=='CLOSING':self.mode='SAFE_OPEN_PENDING'
            return self._result('KEEP_CLOSED' if self.mode=='CONNECTED' else 'OPEN','BLACK_START_EXPLICITLY_UNSUPPORTED')
        ready=(sample['gridFormingReady'] and values['storedEnergyKWh']>=decimal(self.limits['reserveKWh']) and values['criticalServiceKw']>=decimal(self.limits['criticalDemandKw']))
        if not sample['gridAvailable'] and sample['breaker']=='CLOSED':
            self.mode='OPENING';self.target='ISLANDED';self.sync_since=None
            return self._result('OPEN','UNPLANNED_GRID_LOSS_AWAIT_OPEN_READBACK')
        if self.mode=='SAFE_OPEN_PENDING':
            if sample['breaker']=='OPEN':self.mode='DISCONNECTED'
            return self._result('OPEN','SAFE_OPEN_READBACK_REQUIRED')
        if self.mode=='OPENING':
            if sample['breaker']!='OPEN':return self._result('OPEN','AWAIT_OPEN_READBACK')
            self.mode='ISLANDED' if self.target=='ISLANDED' and ready else 'DISCONNECTED';self.target=None
            return self._result('OPEN','ISLAND_SERVICE_READY' if self.mode=='ISLANDED' else 'ISLAND_READINESS_NOT_ESTABLISHED')
        if self.mode=='CONNECTED':
            if sample['breaker']!='CLOSED':self.mode='DISCONNECTED';return self._result('OPEN','UNEXPECTED_OPEN_READBACK')
            if request=='REQUEST_ISLAND':
                if not ready:return self._result('KEEP_CLOSED','PLANNED_ISLAND_READINESS_NOT_ESTABLISHED')
                self.mode='OPENING';self.target='ISLANDED';return self._result('OPEN','PLANNED_ISLAND_AWAIT_OPEN_READBACK')
            return self._result('KEEP_CLOSED','CONNECTED_OBSERVATION')
        if self.mode=='ISLANDED' and not ready:
            self.mode='DISCONNECTED';self.sync_since=None;return self._result('OPEN','CRITICAL_SERVICE_OR_RESERVE_UNAVAILABLE')
        if self.mode=='CLOSING' and (gap is None or gap>p['maxSampleGapMs'] or now-self.close_requested_at>p['closeIntentTimeoutMs']):
            self.mode='SAFE_OPEN_PENDING';self.sync_since=None
            return self._result('OPEN','CLOSE_INTENT_EXPIRED_OR_OBSERVATION_GAP')
        if self.mode=='CLOSING':
            # Recheck permission/sync after the intent: delayed feedback cannot bypass interlocks.
            pass
        elif request=='REQUEST_RECONNECT' and self.mode in {'DISCONNECTED','ISLANDED'}:
            if sample['breaker']!='OPEN':return self._result('OPEN','INITIAL_OPEN_READBACK_REQUIRED')
            self.mode='SYNCHRONIZING';self.sync_since=None
        elif self.mode!='SYNCHRONIZING':
            if sample['breaker']!='OPEN':self.mode='SAFE_OPEN_PENDING';return self._result('OPEN','UNEXPECTED_CLOSED_READBACK')
            return self._result('OPEN','NO_RECONNECTION_REQUEST')
        synchronized=(sample['gridAvailable'] and sample['utilityPermission'] and abs(values['phaseAngleDeg'])<=decimal(p['maxPhaseAngleDeg']) and abs(values['frequencyDeltaHz'])<=decimal(p['maxFrequencyDeltaHz']) and abs(values['voltageDeltaV'])<=decimal(p['maxVoltageDeltaV']))
        if not synchronized:
            self.sync_since=None;self.mode='SYNCHRONIZING'
            return self._result('OPEN','SYNC_OR_PERMISSION_NOT_ESTABLISHED')
        if self.mode=='CLOSING':
            if sample['breaker']=='CLOSED':self.mode='CONNECTED';return self._result('KEEP_CLOSED','CLOSE_READBACK_CONFIRMED')
            return self._result('CLOSE','AWAIT_CLOSE_READBACK')
        if sample['breaker']!='OPEN':
            self.mode='SAFE_OPEN_PENDING';self.sync_since=None;return self._result('OPEN','UNCOMMANDED_CLOSED_READBACK')
        if self.sync_since is None or gap is None or gap>p['maxSampleGapMs']:self.sync_since=sample['observedAtMs']
        if sample['observedAtMs']-self.sync_since>=p['syncDwellMs']:
            self.mode='CLOSING';self.close_requested_at=now;return self._result('CLOSE','SYNC_DWELL_COMPLETE_AWAIT_CLOSE_READBACK')
        return self._result('OPEN','SYNC_DWELL_NOT_COMPLETE')
