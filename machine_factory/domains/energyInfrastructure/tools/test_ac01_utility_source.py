"""Actual signatures and durable replay checks; network verification is separate."""
from copy import deepcopy
import tempfile
import unittest
from pathlib import Path
from ac01_utility_source import UtilityRequestSource,statement,MAX_AGE_MS
from simulator_evidence import sign
from test_signed_protection_source import SensorKeyFixture


class UtilityTests(SensorKeyFixture,unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.source=UtilityRequestSource.create(self.root/'source',self.pin,'b'*64)
        self.body=statement('b'*64,'c'*64,'d'*64,0,10000)

    def consume(self,evidence=None,now=10000,step=0):
        return self.source.consume(evidence or sign(self.body,self.key),self.certificate,'c'*64,'d'*64,step,now)

    def test_valid_intake_reopen_and_replay_refusal(self):
        evidence=sign(self.body,self.key);receipt=self.consume(evidence)
        self.assertEqual(receipt['statement'],self.body)
        self.assertFalse(receipt['operationallyAuthorized'])
        self.source=UtilityRequestSource(self.root/'source',self.pin,'b'*64)
        with self.assertRaisesRegex(ValueError,'replay'):self.consume(evidence)
        self.assertEqual(self.source.inspect()['nextStep'],1)

    def test_signed_scope_and_command_substitutions_do_not_consume(self):
        for field,value in [('candidateSHA256','e'*64),('scenarioSHA256','e'*64),('plantBindingSHA256','e'*64),
                            ('stateSHA256','e'*64),('journalSHA256','e'*64),('commandId','other'),
                            ('storagePowerKw','4'),('utilityPccTargetKw','0'),('step',True),('kind','other')]:
            body={**self.body,field:value}
            with self.subTest(field=field),self.assertRaises(ValueError):self.consume(sign(body,self.key))
            self.assertEqual(self.source.inspect()['nextStep'],0)

    def test_tampered_signature_forged_verification_and_bad_envelopes(self):
        good=sign(self.body,self.key)
        tampered=deepcopy(good);tampered['statement']['issuedAtMs']=9999
        for value in [tampered,{**good,'verified':True},{**good,'signature':'bad!'},
                      {**good,'signature':'x'*17000},{**good,'statement':[]}]:
            with self.assertRaises(ValueError):self.consume(value)
        self.assertEqual(self.source.inspect()['nextStep'],0)

    def test_stale_future_and_clock_regression_refused(self):
        for now in [9999,10000+MAX_AGE_MS+1,True,-1]:
            with self.assertRaises(ValueError):self.consume(now=now)
        self.consume()
        self.body=statement('b'*64,'c'*64,'d'*64,1,9999)
        with self.assertRaises(ValueError):self.consume(now=9999,step=1)
        self.assertEqual(self.source.inspect()['nextStep'],1)

    def test_rebinding_source_and_out_of_order_intake_refused(self):
        with self.assertRaises(ValueError):UtilityRequestSource(self.root/'source','e'*64,'b'*64)
        self.body=statement('b'*64,'c'*64,'d'*64,1,10000)
        with self.assertRaises(ValueError):self.consume(step=1)
        self.assertEqual(self.source.inspect()['nextStep'],0)

    def test_wrong_certificate_pin_cannot_consume_valid_signed_message(self):
        other=UtilityRequestSource.create(self.root/'other','e'*64,'b'*64)
        with self.assertRaisesRegex(ValueError,'pin'):
            other.consume(sign(self.body,self.key),self.certificate,'c'*64,'d'*64,0,10000)
        self.assertEqual(other.inspect()['nextStep'],0)

    def test_intake_is_not_plant_commit_and_never_auto_retries(self):
        receipt=self.consume()
        self.assertEqual(self.source.inspect()['lastReceipt'],receipt)
        # No plant adapter or dispatch API exists here. Reopening cannot reissue.
        reopened=UtilityRequestSource(self.root/'source',self.pin,'b'*64)
        with self.assertRaises(ValueError):reopened.consume(sign(self.body,self.key),self.certificate,'c'*64,'d'*64,0,10000)


if __name__=='__main__':unittest.main()
