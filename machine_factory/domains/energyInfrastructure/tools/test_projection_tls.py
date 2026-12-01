import copy
import os
import unittest
from unittest.mock import patch
from projection_tls import profile_check,channel,project,ENV
from projection_tls_fixture import PROFILE

class ProjectionBoundaryTests(unittest.TestCase):
    def test_no_channel_has_no_fallback(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ValueError):channel()
            with self.assertRaises(ValueError):project({})
    def test_profile_cannot_enable_weak_crypto(self):
        profile_check(PROFILE)
        for key,value in [('versions',['TLSv1.2']),('cipherSuites',['TLS_AES_128_GCM_SHA256'])]:
            p=copy.deepcopy(PROFILE);p['tls'][key]=value
            with self.assertRaises(ValueError):profile_check(p)
        p=copy.deepcopy(PROFILE);p['tls']['keyExchangeGroups']['fallback']=['prime256v1']
        with self.assertRaises(ValueError):profile_check(p)
    def test_profile_cannot_drop_all_suites(self):
        p=copy.deepcopy(PROFILE);p['tls']['cipherSuites']=[]
        with self.assertRaises(ValueError):profile_check(p)
