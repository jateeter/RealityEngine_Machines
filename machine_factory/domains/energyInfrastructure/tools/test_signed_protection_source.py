import hashlib
import json
from pathlib import Path
import ssl
import tempfile
import unittest
from simulator_evidence import command, sign
from signed_protection_source import SignedProtectionSource
from test_independent_protection import sample


class SensorKeyFixture:
    @classmethod
    def setUpClass(cls):
        cls.material = tempfile.TemporaryDirectory()
        root = Path(cls.material.name)
        cls.key = root/'key'; cls.cert = root/'cert'
        command(['genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:secp384r1', '-out', str(cls.key)])
        command(['req', '-new', '-x509', '-key', str(cls.key), '-sha384', '-days', '1', '-subj', '/CN=TEST_ONLY_PROTECTION_SENSOR', '-out', str(cls.cert)])
        cls.certificate = cls.cert.read_text()
        cls.pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cls.certificate)).hexdigest()

    @classmethod
    def tearDownClass(cls): cls.material.cleanup()

    def evidence(self, source, sequence=1, fields=None, **changes):
        s = {'schemaVersion': '1.0.0', 'kind': 'SIGNED_TEST_ONLY_PROTECTION_SAMPLE',
             'plantBindingSHA256': source.config['plantBindingSHA256'], 'epoch': source.config['epoch'],
             'sequence': sequence, 'profileSHA256': source.config['sourcePins']['assets/generic-protection-profile.json'],
             'calibrationRevision': source.config['calibrationRevision'], 'clockUncertaintyMs': 0,
             'sample': sample(**(fields or {})), **changes}
        return sign(s, self.key)


class SignedSourceTests(SensorKeyFixture, unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = SignedProtectionSource.create(self.root/'sensor', self.pin, 'b'*64, 'sensor.1')

    def test_prepared_key_never_caches_signature_or_certificate_validity(self):
        from unittest.mock import patch
        import signed_protection_source as module
        actual = module.command
        with patch.object(module, 'command', wraps=actual) as invoked:
            pending = [self.evidence(self.source), self.evidence(self.source, sequence=2)]
            provider = self.source.provider(lambda: pending.pop(0), self.certificate, lambda: 0)
            provider(); provider()
            verbs = [call.args[0][0] for call in invoked.call_args_list]
            self.assertEqual(verbs.count('x509'), 1)
            self.assertEqual(verbs.count('pkey'), 1)
            self.assertEqual(verbs.count('verify'), 2)
            self.assertEqual(verbs.count('dgst'), 2)
            bad = self.evidence(self.source, sequence=3)
            bad['statement']['sample']['frequencyHz'] = '61'
            with self.assertRaises(ValueError): self.source.accept(bad, self.certificate, 0)
        self.assertEqual(self.source.inspect()['sequence'], 2)

    def test_valid_sample_is_copy_and_replay_survives_reopen(self):
        evidence = self.evidence(self.source)
        accepted = self.source.accept(evidence, self.certificate, 0)
        accepted['voltageV'] = '1'
        self.assertEqual(evidence['statement']['sample']['voltageV'], '230')
        reopened = SignedProtectionSource(self.root/'sensor', self.pin, 'b'*64, 'sensor.1')
        with self.assertRaises(ValueError): reopened.accept(evidence, self.certificate, 0)
        self.assertEqual(reopened.inspect()['sequence'], 1)

    def test_modified_payload_and_caller_verified_flags_rejected(self):
        evidence = self.evidence(self.source); evidence['statement']['sample']['frequencyHz'] = '61'
        with self.assertRaises(ValueError): self.source.accept(evidence, self.certificate, 0)
        evidence = self.evidence(self.source); evidence['verified'] = True
        with self.assertRaises(ValueError): self.source.accept(evidence, self.certificate, 0)
        self.assertEqual(self.source.inspect()['sequence'], 0)

    def test_wrong_scope_profile_epoch_and_sequence_rejected(self):
        for change in [{'plantBindingSHA256': 'c'*64}, {'epoch': 'other'}, {'profileSHA256': 'd'*64}, {'sequence': 2}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.source.accept(self.evidence(self.source, **change), self.certificate, 0)
        self.assertEqual(self.source.inspect()['sequence'], 0)

    def test_stale_future_and_unknown_samples(self):
        with self.assertRaises(ValueError): self.source.accept(self.evidence(self.source), self.certificate, 2001)
        with self.assertRaises(ValueError): self.source.accept(self.evidence(self.source, fields={'observedAtMs': 1}), self.certificate, 0)
        result = self.source.accept(self.evidence(self.source, fields={'quality': 'UNKNOWN', 'voltageV': None}), self.certificate, 0)
        self.assertIsNone(result['voltageV'])

    def test_untrusted_pin_and_bad_units_rejected(self):
        wrong = SignedProtectionSource.create(self.root/'wrong', 'a'*64, 'b'*64, 'sensor.1')
        with self.assertRaises(ValueError): wrong.accept(self.evidence(wrong), self.certificate, 0)
        with self.assertRaises(ValueError): self.source.accept(self.evidence(self.source, fields={'frequencyHz': '60 Hz'}), self.certificate, 0)

    def test_clock_highwater_rejects_reordered_evaluation(self):
        self.source.accept(self.evidence(self.source), self.certificate, 10)
        with self.assertRaises(ValueError): self.source.accept(self.evidence(self.source, sequence=2), self.certificate, 9)

    def test_missing_wrong_scope_and_existing_create_do_not_reseed(self):
        with self.assertRaises(ValueError): SignedProtectionSource(self.root, self.pin, 'b'*64, 'sensor.1')
        with self.assertRaises(ValueError): SignedProtectionSource(self.root/'sensor', self.pin, 'c'*64, 'sensor.1')
        with self.assertRaises(FileExistsError): SignedProtectionSource.create(self.root/'sensor', self.pin, 'b'*64, 'sensor.1')

    def test_mutating_original_input_during_crypto_cannot_change_accepted_sample(self):
        from unittest.mock import patch
        import signed_protection_source as module
        evidence = self.evidence(self.source)
        actual = module.command
        def mutate(args):
            result = actual(args)
            if args[0] == 'dgst' and '-verify' in args:
                evidence['statement']['sample']['voltageV'] = '260'
            return result
        with patch.object(module, 'command', side_effect=mutate):
            accepted = self.source.accept(evidence, self.certificate, 0)
        self.assertEqual(evidence['statement']['sample']['voltageV'], '260')
        self.assertEqual(accepted['voltageV'], '230')

    def test_source_drift_during_crypto_prevents_consumption(self):
        from unittest.mock import patch
        import signed_protection_source as module
        actual_command, actual_contract = module.command, module.contract
        changed = [False]
        def crypto(args):
            result = actual_command(args)
            if args[0] == 'dgst' and '-verify' in args: changed[0] = True
            return result
        with patch.object(module, 'command', side_effect=crypto), patch.object(module, 'contract', side_effect=lambda: {} if changed[0] else actual_contract()):
            with self.assertRaises(ValueError): self.source.accept(self.evidence(self.source), self.certificate, 0)
        self.assertEqual(self.source.inspect()['sequence'], 0)
