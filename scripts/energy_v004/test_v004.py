"""Offline tests: independent values, adverse batch refusal, no wire claims."""
import copy
import unittest
from concurrent.futures import ThreadPoolExecutor
from coverage import audit, inputs
from mqtt_telemetry import TelemetryProjector, TelemetryReceiver


class CoverageTests(unittest.TestCase):
    def test_inventory_accounts_for_every_standard_without_promoting_classes(self):
        report = audit()
        self.assertEqual(len(report['standards']), 50)
        self.assertEqual(len(report['nominalAssets']), 16)
        self.assertEqual(report['sourcePointCount'], 49)
        self.assertFalse(report['normativeCoverageComplete'])
        self.assertFalse(report['EI04Closed'])
        self.assertEqual(report['orphanCoverageRows'], [])
        self.assertEqual(len(report['functionalRoles']),19)
        self.assertEqual(set(report['unboundFunctionalRoles']), {'utility-grid','battery-inverter','demand-response-peer','threat-feed','carbon-provider','market-peer'})
        self.assertEqual(report['additionalNominalAssetsWithoutPlanningRole'], ['hvac','pcc','thermal'])
        self.assertTrue(all(not r['normativeClassQualified'] for r in report['nominalAssets']))

    def test_role_gaps_and_inverter_topology_cannot_be_silently_promoted(self):
        roles=audit()['functionalRoles']
        for change in ('missing','duplicate','unknown-asset','wrong-kind','pv-as-battery-inverter','false-claim'):
            candidate=copy.deepcopy(roles)
            by={r['roleId']:r for r in candidate}
            if change=='missing': candidate.pop()
            elif change=='duplicate': candidate.append(candidate[0])
            elif change=='unknown-asset': by['meter']['assetIds']=['missing']
            elif change=='wrong-kind': by['meter']['assetIds']=['pv']
            elif change=='pv-as-battery-inverter':
                by['battery-inverter']['assetIds']=['inverter']
                by['battery-inverter']['disposition']='NOMINAL_MODEL_PRESENT_ROLE_ACCEPTANCE_OPEN'
            else: by['utility-grid']['disposition']='NOMINAL_MODEL_PRESENT_ROLE_ACCEPTANCE_OPEN'
            with self.subTest(change=change), self.assertRaises(ValueError): audit(candidate)


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.manifest, _ = inputs()
        self.projector = TelemetryProjector(self.manifest, owner='owned-test', session='session-1', collector_epoch='epoch-1')
        points = [p for d in self.manifest['devices'] for p in d['points']]
        self.snapshot = {'sequence': 1, 'receivedAtMs': 10000, 'collectorEpoch': 'epoch-1',
                         'clockBasis': 'COLLECTOR_RECEIPT_NOT_DEVICE_EVENT_TIME',
                         'quality': 'GOOD_SYNTHETIC', 'synthetic': True,
                         'values': {p['sourceId']: '0' for p in points},
                         'normalizedValues': {p['sourceId']: p['bias'] for p in points}}

    def test_all_49_points_preserve_independent_values_units_and_owner(self):
        source = 'synthetic.bacnet.allassets.pcc.net_import_kw'
        self.snapshot['values'][source] = '8.276896'
        self.snapshot['normalizedValues'][source] = '0.508276896'
        messages = self.projector.project(self.snapshot, now_ms=11000)
        self.assertEqual(len(messages), 49)
        value = next(m['payload'] for m in messages if m['payload']['sourceId'] == source)
        self.assertEqual((value['value'], value['normalizedValue'], value['unit']), ('8.276896', '0.508276896', 'kW'))
        self.assertEqual(value['expiresAtMs'], 15000)
        self.assertNotIn('deviceEventTime', value)
        self.assertEqual(value['clockBasis'], 'COLLECTOR_RECEIPT_NOT_DEVICE_EVENT_TIME')
        self.assertTrue(all('/session-1/telemetry/' in m['topic'] and not m['retain'] for m in messages))
        self.assertFalse(any('command' in m['topic'] for m in messages))

    def assert_refused_without_consumption(self, snapshot, **kwargs):
        with self.assertRaises((ValueError, KeyError)):
            self.projector.project(snapshot, now_ms=kwargs.pop('now_ms', 11000), **kwargs)
        self.assertEqual(self.projector.sequence, -1)
        self.assertEqual(len(self.projector.project(self.snapshot, now_ms=11000)), 49)

    def test_bad_final_point_is_atomic(self):
        bad = copy.deepcopy(self.snapshot)
        bad['values'][next(reversed(bad['values']))] = 'NaN'
        self.assert_refused_without_consumption(bad)

    def test_missing_extra_normalization_and_quality_refusals(self):
        source = next(iter(self.snapshot['values']))
        for kind in ('missing', 'extra', 'normalization', 'quality', 'epoch', 'clock', 'synthetic', 'boolean-sequence'):
            with self.subTest(kind=kind):
                self.setUp()
                bad = copy.deepcopy(self.snapshot)
                if kind == 'missing': del bad['values'][source]
                elif kind == 'extra': bad['values']['unknown'] = '0'
                elif kind == 'normalization': bad['normalizedValues'][source] = '0.9'
                elif kind == 'quality': bad['quality'] = 'FAULT'
                elif kind == 'epoch': bad['collectorEpoch'] = 'epoch-2'
                elif kind == 'clock': bad['clockBasis'] = 'DEVICE_EVENT_TIME'
                elif kind == 'synthetic': bad['synthetic'] = False
                else: bad['sequence'] = True
                self.assert_refused_without_consumption(bad)

    def test_expiration_future_and_retained_refusals(self):
        for kwargs in ({'now_ms':15000}, {'now_ms':9999}, {'retained':True}):
            with self.subTest(kwargs=kwargs):
                self.setUp()
                self.assert_refused_without_consumption(self.snapshot, **kwargs)

    def test_duplicates_and_time_rollback_require_new_evidence(self):
        self.projector.project(self.snapshot, now_ms=11000)
        with self.assertRaises(ValueError): self.projector.project(self.snapshot, now_ms=11001)
        newer = copy.deepcopy(self.snapshot); newer['sequence'] = 2; newer['receivedAtMs'] = 9999
        with self.assertRaises(ValueError): self.projector.project(newer, now_ms=11001)
        self.assertEqual(self.projector.sequence, 1)

    def test_concurrent_duplicate_is_projected_once(self):
        def attempt(_):
            try:
                return len(self.projector.project(self.snapshot, now_ms=11000))
            except ValueError:
                return 0
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sorted(pool.map(attempt, range(8))), [0]*7 + [49])

    def test_unsafe_topics_and_widened_ttl(self):
        for owner in ('other/owner', '+', '#', ''):
            with self.assertRaises(ValueError):
                TelemetryProjector(self.manifest, owner=owner, session='s', collector_epoch='e')
        bad = copy.deepcopy(self.manifest); bad['ttlMs'] = 5001
        with self.assertRaises(ValueError): TelemetryProjector(bad, owner='o', session='s', collector_epoch='e')


class ReceiverTests(unittest.TestCase):
    setUp = ProjectionTests.setUp
    def test_wire_boundary_rejects_tampering_and_retains_cursor(self):
        message = self.projector.project(self.snapshot, now_ms=11000)[0]
        for field, value in [('unit','MW'), ('mappingSHA256','bad'), ('session','other'),
                             ('synthetic',1), ('expiresAtMs',20000), ('normalizedValue','0.99'),
                             ('collectorEpoch','epoch-2'), ('quality','FAULT')]:
            receiver = TelemetryReceiver(self.manifest, owner='owned-test', session='session-1', collector_epoch='epoch-1')
            bad = dict(message['payload']); bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                receiver.accept(message['topic'], bad, now_ms=11000, retained=False)
            self.assertEqual(receiver.sequences,{})
            self.assertEqual(receiver.accept(message['topic'], message['payload'], now_ms=11000, retained=False),message['payload'])
            with self.assertRaises(ValueError):
                receiver.accept(message['topic'], message['payload'], now_ms=11001, retained=False)

    def test_expired_retained_and_topic_refusals(self):
        message = self.projector.project(self.snapshot, now_ms=11000)[0]
        for topic, now, retained in [(message['topic'],15000,False), (message['topic'],9999,False),
                                      (message['topic'],11000,True), (message['topic']+'/other',11000,False)]:
            receiver = TelemetryReceiver(self.manifest, owner='owned-test', session='session-1', collector_epoch='epoch-1')
            with self.assertRaises(ValueError): receiver.accept(topic,message['payload'],now_ms=now,retained=retained)
            self.assertEqual(receiver.sequences,{})


if __name__ == '__main__':
    unittest.main()
