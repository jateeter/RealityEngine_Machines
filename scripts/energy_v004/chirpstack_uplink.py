"""Synthetic ChirpStack JSON uplink profile, not a LoRaWAN stack or Source writer.

Publisher authentication and explicit session/meter-epoch enrollment belong to
independent authority. No join, downlink, radio, key or MIC processing exists.
"""
import base64
import binascii
import copy
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import re
import struct
from threading import Lock
from uuid import UUID


def canonical_uuid(value):
    if not isinstance(value,str) or str(UUID(value)) != value:
        raise ValueError('Canonical UUID required')
    return value


def hex_id(value,length):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{'+str(length)+'}',value):
        raise ValueError('Exact lowercase hex identity required')
    return value


def integer(value,maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Bounded unsigned integer required')
    return value


class SyntheticChirpStackUplink:
    def __init__(self, *, application_id, dev_eui, dev_addr, gateway_ids, session_epoch, meter_epoch, ttl_ms=5000):
        self.application=canonical_uuid(application_id)
        self.device=hex_id(dev_eui,16)
        self.address=hex_id(dev_addr,8)
        self.gateways=frozenset(hex_id(g,16) for g in gateway_ids)
        if not self.gateways or not isinstance(session_epoch,str) or not session_epoch or not isinstance(meter_epoch,str) or not meter_epoch:
            raise ValueError('Explicit gateway/session/meter binding required')
        self.session=session_epoch;self.meter=meter_epoch
        self.ttl=integer(ttl_ms,5000)
        if self.ttl==0: raise ValueError('Positive TTL required')
        self.last_counter=-1;self.last_time=-1;self.last_import=-1
        self.ids=set();self.lock=Lock()
        self.topic=f'application/{self.application}/device/{self.device}/event/up'

    def accept(self,topic,event,*,received_at_ms,retained,synthetic):
        with self.lock:
            received=integer(received_at_ms,2**63-1)
            if retained is not False or synthetic is not True or topic != self.topic:
                raise ValueError('Only fresh synthetic bound application uplinks accepted')
            if len(json.dumps(event,allow_nan=False).encode())>16384:
                raise ValueError('Event exceeds fixture profile size')
            info=event['deviceInfo']
            if info['applicationId'] != self.application or info['devEui'] != self.device or event['devAddr'] != self.address:
                raise ValueError('Device/application/session-address mismatch')
            if event.get('joinServerContext') not in (None,{}) or event.get('object') not in (None,{}):
                raise ValueError('Encrypted application context or unselected application codec refused')
            if type(event['fPort']) is not int or event['fPort']!=10:
                raise ValueError('Only project fixture FPort 10 is selected')
            # Proto3 JSON can omit uint32's default zero. It never resets an
            # already-used session; monotonic checks below still apply.
            counter=integer(event.get('fCnt',0),2**32-1)
            event_id=canonical_uuid(event['deduplicationId'])
            timestamp=event['time']
            if not isinstance(timestamp,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})',timestamp):
                raise ValueError('RFC3339 event time required')
            event_ms=int(datetime.fromisoformat(timestamp.replace('Z','+00:00')).timestamp()*1000)
            if not 0 <= received-event_ms < self.ttl:
                raise ValueError('Expired/future event; arrival cannot renew original TTL')
            gateways=event['rxInfo']
            if not isinstance(gateways,list) or not 1<=len(gateways)<=8:
                raise ValueError('Bounded gateway provenance required')
            ids=[hex_id(g['gatewayId'],16) for g in gateways]
            if len(set(ids))!=len(ids) or not set(ids)<=self.gateways:
                raise ValueError('Unknown/duplicate gateway provenance')
            try:
                if not isinstance(event['data'],str) or len(event['data'])!=12: raise ValueError('Nine-byte project payload required')
                raw=base64.b64decode(event['data'],validate=True)
                if len(raw)!=9: raise ValueError('Nine-byte project payload required')
                version,power_w,import_wh=struct.unpack('>BiI',raw)
            except (binascii.Error,struct.error) as exc:
                raise ValueError('Invalid compact energy payload') from exc
            if version!=1: raise ValueError('Unsupported project codec version')
            if counter<=self.last_counter or event_ms<self.last_time or import_wh<self.last_import or event_id in self.ids:
                raise ValueError('Replay/time rollback/meter discontinuity; explicit re-enrollment required')
            common={'kind':'SYNTHETIC_CHIRPSTACK_ENERGY_METRIC_NOT_SOURCE_WRITE','synthetic':True,
                    'applicationId':self.application,'devEui':self.device,'devAddr':self.address,
                    'sessionEpoch':self.session,'meterEpoch':self.meter,'deduplicationId':event_id,'fCnt':counter,
                    'originalEventTime':timestamp,'eventAtMs':event_ms,'receivedAtMs':received,'expiresAtMs':event_ms+self.ttl,
                    'clockBasis':'CHIRPSTACK_EVENT_TIME_NOT_QUALIFIED_DEVICE_CAPTURE_TIME',
                    'rxInfo':copy.deepcopy(gateways),'regionConfigId':event.get('regionConfigId'),
                    'payloadSHA256':hashlib.sha256(raw).hexdigest(),'controlAction':'DENY'}
            records=[dict(common,metric='net_import_power',value=str(Decimal(power_w)/1000),unit='kW',quantum='0.001'),
                     dict(common,metric='cumulative_import_energy',value=str(Decimal(import_wh)/1000),unit='kWh',quantum='0.001')]
            # This is not a device uncertainty budget or an approved Source map.
            self.last_counter,self.last_time,self.last_import=counter,event_ms,import_wh
            self.ids.add(event_id)
            if len(self.ids)>1024: self.ids={event_id} # counter monotonicity persists
            return records
