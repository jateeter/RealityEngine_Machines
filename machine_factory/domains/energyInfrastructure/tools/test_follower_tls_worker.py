import threading,unittest
from unittest.mock import patch
from follower_tls_worker import FollowerTlsWorker
from tls_native_worker import TlsNativeWorker
from test_tls_native_worker import WireSpy,RESULT
class FollowerSourceFence(unittest.TestCase):
    def test_each_owner_call_checks_current_package_before_validator(self):
        core=FollowerTlsWorker.__new__(FollowerTlsWorker);core._closed=False;core._lock=threading.RLock();core._owner=None;core._source_pins={'asset':'original'};calls=[]
        with patch('follower_tls_worker.source_snapshot',return_value={'asset':'original'}):
            core.bind_owner(lambda:calls.append(True) or True);self.assertTrue(core._owner());self.assertTrue(core._owner())
        with patch('follower_tls_worker.source_snapshot',return_value={'asset':'changed'}):self.assertFalse(core._owner())
        self.assertEqual(len(calls),2)
    def test_inherits_refusal_when_callback_lacks_live_owner_checks(self):
        core=FollowerTlsWorker.__new__(FollowerTlsWorker);core._lock=threading.RLock();core._closed=False;core._sequence=0;core._process=None;core._owner=lambda:True
        core._socket=WireSpy([{'kind':'RESULT','id':1,'result':RESULT}])
        with self.assertRaises(ValueError):core._exchange('ATTEMPT')
        self.assertTrue(core._closed)
    def test_unknown_worker_profile_refused_before_any_build_or_network(self):
        from run_authenticated_voter_workers import run
        with patch('run_authenticated_voter_workers.build') as build:
            with self.assertRaises(ValueError):run(*([None]*12),worker_names=('untrusted',))
            build.assert_not_called()
if __name__=='__main__':unittest.main()
