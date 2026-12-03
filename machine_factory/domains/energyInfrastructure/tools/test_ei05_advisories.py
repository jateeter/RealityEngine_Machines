from copy import deepcopy
import unittest
from check_ei05_advisories import evaluate,version

class AdvisoryTests(unittest.TestCase):
    def test_fix_boundary_does_not_silence_pending_disclosure(self):
        review={'advisories':[{'id':'fixture','component':'pythonOpenSSL','introduced':'4.1.0','fixed':'4.1.1','disposition':'OPEN','exposureAssessment':'pending'}],'announcements':[],'databaseVintage':'fixture','independentApproval':'PENDING'}
        runtime={'host':{'linkedOpenSSL':'OpenSSL 4.1.0 date','nodeVersions':{'openssl':'3.5.9'}}}
        self.assertEqual(evaluate(review,runtime)['status'],'BLOCKED_OPEN_ADVISORIES')
        runtime['host']['linkedOpenSSL']='OpenSSL 4.1.1 date'
        self.assertEqual(evaluate(review,runtime)['status'],'NO_MATCH_IN_BOUNDED_REVIEW_NOT_CLEARANCE')
        review['announcements']=[{'status':'OPEN_PENDING_DISCLOSURE'}]
        self.assertEqual(evaluate(review,runtime)['status'],'BLOCKED_OPEN_ADVISORIES')
    def test_unknown_version_cannot_pass(self):
        for value in ['4.1','4.1.0-dev','4.1.0+vendor',None]:
            with self.assertRaises(ValueError):version(value)
