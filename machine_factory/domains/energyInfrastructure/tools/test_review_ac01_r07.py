from copy import deepcopy
import json
import unittest
from review_ac01_r07 import ROOT, assess, validate_scope


class ApplicabilityReview(unittest.TestCase):
    def setUp(self):self.scope=json.loads((ROOT/'acceptance/ac01-r07-supported-profile.json').read_text())

    def test_scope_integrity_not_wire_qualification(self):
        r=assess();self.assertTrue(r['scopeIntegrityPass']);self.assertFalse(r['actualUtilityFramingIsOasis']);self.assertEqual(r['qualifiedOasisOperations'],[])

    def test_promoted_claims_refused(self):
        for field in ['fullConformance','specialistIntegrationQualified','signedCertificateIssued','completeCaseExecuted','domainAdmission','nativeSoapWsdlToolchainRequired']:
            changed=deepcopy(self.scope);changed[field]=True;self.assertTrue(validate_scope(changed),field)

    def test_operation_or_error_claim_refused(self):
        for field,value in [('qualifiedOasisOperations',['EiEvent']),('unsupportedEiOperationErrorContract','QUALIFIED'),('actualUtilityWire','OASIS_SOAP')]:
            changed=deepcopy(self.scope);changed[field]=value;self.assertTrue(validate_scope(changed))

    def test_missing_limitation_or_standard_refused(self):
        changed=deepcopy(self.scope);changed['rows'][0]['limitation']='';self.assertTrue(validate_scope(changed))
        changed=deepcopy(self.scope);changed['rows'].pop();self.assertTrue(validate_scope(changed))


if __name__=='__main__':unittest.main()
