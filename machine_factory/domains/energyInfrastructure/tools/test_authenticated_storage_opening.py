from copy import deepcopy
import hashlib
import unittest
from run_authenticated_storage_opening import ROOT,expected_opening,validate_response,MUTATIONS
from run_integrated_accounting import provider_read

class OpeningBoundaryTests(unittest.TestCase):
    def expected(self):
        path='assets/storage-device-opening-profile.json'
        selector={'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION','profilePath':path,'profileSHA256':hashlib.sha256((ROOT/path).read_bytes()).hexdigest()}
        return expected_opening(selector,'a'*64)
    def test_exact_response_preserves_trusted_expectation(self):
        request,response=self.expected();before=deepcopy(request);selected=validate_response(request,response);selected['profilePath']='changed'
        self.assertEqual(request,before);self.assertNotEqual(response['selector']['profilePath'],'changed')
    def test_modified_fields_rejected_before_selection(self):
        for name,mutate in MUTATIONS.items():
            with self.subTest(name=name):
                request,response=self.expected();mutate(response)
                with self.assertRaises(ValueError):validate_response(request,response)
    def test_nonce_separates_identical_checkpoint_requests(self):
        a,response=self.expected();b=deepcopy(a);b['requestNonce']='b'*64
        with self.assertRaises(ValueError):validate_response(b,response)
    def test_unsigned_authority_or_request_injection_refused(self):
        for name in ['authenticatedOpeningHandoff','operationallyAuthorized','factorRequest']:
            request,response=self.expected();response[name]=True
            with self.assertRaises(ValueError):validate_response(request,response)
    def test_resource_scope_refused_before_network_context(self):
        for resource,payload in [('/unknown',None),('/factors',{'nonce':'x'}),('/opening-checkpoint',None)]:
            with self.assertRaises(ValueError):provider_read({},None,None,'x','y',resource=resource,request_payload=payload)

if __name__=='__main__':unittest.main()
