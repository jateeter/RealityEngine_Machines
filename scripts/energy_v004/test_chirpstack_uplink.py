import base64
import copy
import struct
import unittest
from chirpstack_uplink import SyntheticChirpStackUplink

APP='11111111-1111-4111-8111-111111111111'
DEVICE='0102030405060708'
GATEWAY='0807060504030201'


class UplinkTests(unittest.TestCase):
    def setUp(self):
        self.reader=SyntheticChirpStackUplink(application_id=APP,dev_eui=DEVICE,dev_addr='00112233',gateway_ids=[GATEWAY],session_epoch='sim-session',meter_epoch='sim-meter')
        self.now=1767225600000
        self.event={'deduplicationId':'22222222-2222-4222-8222-222222222222','time':'2026-01-01T00:00:00Z',
                    'deviceInfo':{'applicationId':APP,'devEui':DEVICE},'devAddr':'00112233','fPort':10,'fCnt':1,
                    'data':base64.b64encode(struct.pack('>BiI',1,8277,12345)).decode(),
                    'rxInfo':[{'gatewayId':GATEWAY,'rssi':-40,'snr':8.5}],'regionConfigId':'synthetic-only'}

    def accept(self,event=None,**kwargs):
        return self.reader.accept(kwargs.pop('topic',self.reader.topic),self.event if event is None else event,
                                  received_at_ms=kwargs.pop('received_at_ms',self.now+100),
                                  retained=kwargs.pop('retained',False),synthetic=kwargs.pop('synthetic',True))

    def test_independent_values_and_original_provenance(self):
        records=self.accept()
        self.assertEqual([(r['value'],r['unit']) for r in records],[('8.277','kW'),('12.345','kWh')])
        self.assertEqual(records[0]['rxInfo'],self.event['rxInfo'])
        self.assertEqual(records[0]['expiresAtMs'],self.now+5000)
        self.assertEqual(records[0]['controlAction'],'DENY')
        self.assertNotIn('sourceId',records[0])

    def test_duplicate_retained_downlink_and_non_synthetic_refused(self):
        for kwargs in ({'retained':True},{'synthetic':False},{'topic':self.reader.topic.replace('event/up','command/down')}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError): self.accept(**kwargs)
            self.assertEqual(self.reader.last_counter,-1)
        self.accept()
        with self.assertRaises(ValueError): self.accept()

    def test_identity_codec_gateway_and_payload_mutations_are_atomic(self):
        for mutation in ('app','device','address','gateway','join-context','object','port','boolean-counter','short-data','version'):
            self.setUp();bad=copy.deepcopy(self.event)
            if mutation=='app': bad['deviceInfo']['applicationId']='foreign'
            elif mutation=='device': bad['deviceInfo']['devEui']='ffffffffffffffff'
            elif mutation=='address': bad['devAddr']='ffffffff'
            elif mutation=='gateway': bad['rxInfo'][0]['gatewayId']='ffffffffffffffff'
            elif mutation=='join-context': bad['joinServerContext']={'sessionKeyId':'opaque'}
            elif mutation=='object': bad['object']={'alternateCodec':1}
            elif mutation=='port': bad['fPort']=0
            elif mutation=='boolean-counter': bad['fCnt']=True
            elif mutation=='short-data': bad['data']='AA=='
            else: bad['data']=base64.b64encode(struct.pack('>BiI',2,1,1)).decode()
            with self.subTest(mutation=mutation),self.assertRaises(ValueError): self.accept(bad)
            self.assertEqual(self.reader.last_counter,-1)
            self.accept()

    def test_original_ttl_and_future_time_refused(self):
        for now in (self.now-1,self.now+5000):
            with self.assertRaises(ValueError):self.accept(received_at_ms=now)
        self.assertEqual(self.reader.last_counter,-1)

    def test_counter_reset_and_meter_discontinuity_do_not_regrant(self):
        self.accept();bad=copy.deepcopy(self.event);bad['deduplicationId']='33333333-3333-4333-8333-333333333333';bad['fCnt']=2
        bad['data']=base64.b64encode(struct.pack('>BiI',1,0,1)).decode()
        with self.assertRaises(ValueError):self.accept(bad)
        self.assertEqual(self.reader.last_counter,1)
        reset=copy.deepcopy(self.event);reset.pop('fCnt')
        with self.assertRaises(ValueError):self.accept(reset)

    def test_proto3_default_counter_zero_is_not_a_reset(self):
        self.event.pop('fCnt');self.accept();self.assertEqual(self.reader.last_counter,0)
        with self.assertRaises(ValueError):self.accept()


if __name__=='__main__':unittest.main()
