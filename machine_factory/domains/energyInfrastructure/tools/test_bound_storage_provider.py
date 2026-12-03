from copy import deepcopy
import unittest
from unittest.mock import patch
from run_bound_storage_provider import evaluate_received

class ProviderBoundaryTests(unittest.TestCase):
    def test_provider_cannot_replace_request_or_journal(self):
        built={'factorRequest':{'kind':'captured-before-acquisition'},'carbonLedger':{'journal':{'headSHA256':'trusted'},'factors':[{'before':True}]}}
        response={'factors':[{'after':True}]};original=deepcopy(built)
        with patch('run_bound_storage_provider.worker',return_value={'ok':True}) as worker:
            self.assertTrue(evaluate_received(built,response)['ok'])
            forwarded=worker.call_args.kwargs['input']
            self.assertEqual(forwarded['factorRequest'],original['factorRequest']);self.assertEqual(forwarded['carbonLedger']['journal'],original['carbonLedger']['journal']);self.assertEqual(built,original)
    def test_unexpected_response_fields_refused_before_worker(self):
        with patch('run_bound_storage_provider.worker') as worker:
            for value in [None,[],{}, {'factors':[],'factorRequest':{}},{'factors':[],'journal':{}}]:
                with self.assertRaises(ValueError):evaluate_received({},value)
            worker.assert_not_called()

if __name__=='__main__':unittest.main()
