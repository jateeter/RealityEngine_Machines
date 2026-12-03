from copy import deepcopy
import unittest
from microgrid_lifecycle import MicrogridLifecycle


def reading(t,breaker='OPEN',**changes):
    data={'sequence':t,'observedAtMs':t,'clockUncertaintyMs':10,'quality':'GOOD','breaker':breaker,'gridAvailable':True,'gridFormingReady':True,'storedEnergyKWh':'5','voltageV':'230','frequencyHz':'60','phaseAngleDeg':'0','frequencyDeltaHz':'0','voltageDeltaV':'0','criticalServiceKw':'2','localControllerAvailable':True,'protectionTripped':False,'aiAvailable':True,'networkAvailable':True,'utilityPermission':True}
    data.update(changes);return data


def connect(controller):
    for t in range(100,1200,100):
        out=controller.advance(reading(t),t,'REQUEST_RECONNECT' if t==100 else 'OBSERVE')
        if t<1100:assert out['breakerIntent']=='OPEN'
    assert out['mode']=='CLOSING' and out['breakerIntent']=='CLOSE'
    out=controller.advance(reading(1200,'CLOSED'),1200)
    assert out['mode']=='CONNECTED'
    return out


class LifecycleTests(unittest.TestCase):
    def test_close_intent_is_not_connected_state(self):
        c=MicrogridLifecycle()
        for t in range(100,1200,100):out=c.advance(reading(t),t,'REQUEST_RECONNECT' if t==100 else 'OBSERVE')
        self.assertEqual(out['mode'],'CLOSING');self.assertFalse(out['hardwareOperationPerformed'])
        self.assertEqual(c.advance(reading(1200),1200)['mode'],'CLOSING')
        self.assertEqual(c.advance(reading(1300,'CLOSED'),1300)['mode'],'CONNECTED')

    def test_planned_island_requires_open_readback_and_critical_service(self):
        c=MicrogridLifecycle();connect(c)
        out=c.advance(reading(1300,'CLOSED'),1300,'REQUEST_ISLAND');self.assertEqual(out['mode'],'OPENING')
        self.assertEqual(c.advance(reading(1400,'CLOSED'),1400)['mode'],'OPENING')
        self.assertEqual(c.advance(reading(1500),1500)['mode'],'ISLANDED')
        out=c.advance(reading(1600,criticalServiceKw='1'),1600);self.assertEqual(out['mode'],'DISCONNECTED');self.assertEqual(out['breakerIntent'],'OPEN')

    def test_unplanned_grid_loss_and_ai_network_loss(self):
        c=MicrogridLifecycle();connect(c)
        out=c.advance(reading(1300,'CLOSED',gridAvailable=False,aiAvailable=False,networkAvailable=False),1300)
        self.assertEqual(out['breakerIntent'],'OPEN');self.assertEqual(out['mode'],'OPENING')
        out=c.advance(reading(1400,gridAvailable=False,aiAvailable=False,networkAvailable=False),1400)
        self.assertEqual(out['mode'],'ISLANDED')

    def test_black_start_is_explicitly_unsupported(self):
        c=MicrogridLifecycle();out=c.advance(reading(100,gridAvailable=False),100,'REQUEST_BLACK_START')
        self.assertFalse(out['blackStartSupported']);self.assertEqual(out['mode'],'DISCONNECTED');self.assertEqual(out['breakerIntent'],'OPEN')

    def test_sync_interlocks_each_block_close(self):
        for changes in [{'utilityPermission':False},{'phaseAngleDeg':'11'},{'frequencyDeltaHz':'0.2'},{'voltageDeltaV':'11'},{'gridAvailable':False}]:
            with self.subTest(changes=changes):
                c=MicrogridLifecycle()
                for t in range(100,1500,100):out=c.advance(reading(t,**changes),t,'REQUEST_RECONNECT' if t==100 else 'OBSERVE')
                self.assertNotEqual(out['breakerIntent'],'CLOSE')

    def test_sync_dwell_cannot_skip_observations(self):
        c=MicrogridLifecycle();c.advance(reading(100),100,'REQUEST_RECONNECT')
        out=c.advance(reading(1200),1200);self.assertEqual(out['reason'],'SYNC_DWELL_NOT_COMPLETE')

    def test_revoked_permission_and_gap_block_delayed_close_ack(self):
        for t,changes in [(1200,{'utilityPermission':False}),(1800,{})]:
            with self.subTest(t=t):
                c=MicrogridLifecycle()
                for tick in range(100,1200,100):c.advance(reading(tick),tick,'REQUEST_RECONNECT' if tick==100 else 'OBSERVE')
                out=c.advance(reading(t,'CLOSED',**changes),t);self.assertNotEqual(out['mode'],'CONNECTED');self.assertEqual(out['breakerIntent'],'OPEN')

    def test_local_protection_latch_survives_stale_and_healthy_samples(self):
        c=MicrogridLifecycle();connect(c)
        out=c.advance(reading(1300,'CLOSED',frequencyHz='61',aiAvailable=False,networkAvailable=False),1300)
        self.assertEqual(out['mode'],'TRIPPED')
        out=c.advance(reading(1300),1400);self.assertEqual(out['mode'],'TRIPPED')
        out=c.advance(reading(1500),1500,'REQUEST_RECONNECT');self.assertEqual(out['mode'],'TRIPPED');self.assertEqual(out['breakerIntent'],'OPEN')

    def test_unknown_stale_replayed_and_uncertain_inputs_open(self):
        for changes,now in [({'quality':'UNKNOWN'},100),({'observedAtMs':0},500),({'clockUncertaintyMs':21},100)]:
            c=MicrogridLifecycle();out=c.advance(reading(100,**changes),now);self.assertEqual(out['breakerIntent'],'OPEN');self.assertEqual(out['mode'],'SAFE_OPEN_PENDING')
        c=MicrogridLifecycle();c.advance(reading(100),100)
        self.assertEqual(c.advance(reading(100),200)['mode'],'SAFE_OPEN_PENDING')

    def test_reserve_gridforming_and_local_controller_are_required(self):
        for changes in [{'storedEnergyKWh':'2.9'},{'gridFormingReady':False},{'localControllerAvailable':False}]:
            c=MicrogridLifecycle();connect(c);out=c.advance(reading(1300,'CLOSED',**changes),1300,'REQUEST_ISLAND')
            self.assertNotEqual(out['mode'],'ISLANDED')
            if changes.get('localControllerAvailable') is False:self.assertEqual(out['breakerIntent'],'OPEN')

    def test_uncommanded_close_is_refused(self):
        c=MicrogridLifecycle();out=c.advance(reading(100,'CLOSED'),100);self.assertEqual(out['mode'],'SAFE_OPEN_PENDING');self.assertEqual(out['breakerIntent'],'OPEN')

    def test_clock_request_and_fields_are_strict(self):
        c=MicrogridLifecycle();c.advance(reading(100),100)
        with self.assertRaises(ValueError):c.advance(reading(100),100)
        with self.assertRaises(ValueError):c.advance(reading(200),200,'OVERRIDE_CARBON')
        bad=reading(200);bad['modelConfidence']=1
        with self.assertRaises(ValueError):c.advance(bad,200)
