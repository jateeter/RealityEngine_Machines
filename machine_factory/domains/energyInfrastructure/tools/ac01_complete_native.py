"""Fresh all-required native decisions; historical role-separated lane is unchanged."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import threading
import time
from native_observation_fanout import RequiredNativeFanout
from prepared_storage_adapter import source_snapshot

PROFILE = 'AC01_COMPLETE_FIVE_VOTER_V1'


def voting_set(ci_root):
    path = Path(ci_root) / 'scripts/lib/voting_set.py'
    spec = importlib.util.spec_from_file_location('ac01_current_voting_set', path)
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    names = tuple(module.VOTING_RUNTIMES)
    if len(names) != 5 or len(set(names)) != 5:
        raise ValueError('Reviewed five-voter native profile required')
    return names


class CompleteNativeGroup:
    def __init__(self, names, members, on_failure, deadline_ms):
        if (len(names) != 5 or len(set(names)) != 5 or set(names) != set(members)
                or len({id(v) for v in members.values()}) != 5
                or type(deadline_ms) is not int or deadline_ms <= 0):
            raise ValueError('Five distinct original native voters and review deadline required')
        self.required_members = tuple(names);self._members = dict(members)
        first = members[names[0]]
        self.epoch, self.revision, self.lease_ms = first.epoch, first.revision, first.lease_ms
        if any((v.epoch, v.revision, v.lease_ms) != (self.epoch, self.revision, self.lease_ms) for v in members.values()):
            raise ValueError('Original voter grant scopes differ')
        self._bound = False;self._revoked = False;self._audit = []
        self._lock = threading.RLock();self._failure = on_failure;self._failed = False
        self.deadline_ms = deadline_ms;self._pins = source_snapshot()

    @property
    def audit(self):return deepcopy(self._audit)

    def bind_owner(self, validator):
        with self._lock:
            if self._bound or self._revoked:raise ValueError('Original owner cannot be rebound')
            try:
                for member in self._members.values():
                    member.bind_owner(lambda: not self._revoked and int(time.time()*1000) < self.deadline_ms and validator())
                self._bound = True
            except BaseException:self._fail();raise

    def revoke(self):
        self._revoked = True;errors = []
        for name, member in self._members.items():
            try:member.revoke()
            except BaseException:errors.append(name)
        if errors:raise ValueError('Native revocation unconfirmed: ' + ','.join(errors))

    def _fail(self):
        try:
            if not self._failed:self._failed = True;self._failure()
        finally:self.revoke()

    def close(self):
        self._revoked = True;errors = []
        for name, member in self._members.items():
            try:member.close()
            except BaseException:errors.append(name)
        if errors:raise ValueError('Native close unconfirmed: ' + ','.join(errors))

    def _invoke(self, method, *args):
        with self._lock:
            event = {'method': method, 'voters': list(self.required_members), 'followers': [],
                     'followersVote': False, 'memberResults': {}, 'result': 'REFUSED',
                     'profile': PROFILE}
            try:
                if not self._bound or self._revoked or int(time.time()*1000) >= self.deadline_ms:
                    raise ValueError('Native group unbound/revoked or execution review expired')
                if source_snapshot() != self._pins:raise ValueError('Complete native source drift')
                for name in self.required_members:
                    event['memberResults'][name] = deepcopy(RequiredNativeFanout.validate(getattr(self._members[name], method)(*args)))
                results = list(event['memberResults'].values())
                if any(v != results[0] for v in results) or (method == 'deliver' and results[0]['ingested'] is not True):
                    raise ValueError('Five required native decisions disagree')
                if int(time.time()*1000) >= self.deadline_ms or source_snapshot() != self._pins:
                    raise ValueError('Review expired or source drift before publishing native agreement')
                event['result'] = 'AGREES';self._audit.append(event)
                return deepcopy(results[0])
            except BaseException:
                self._audit.append(event);self._fail();raise

    def deliver(self, *args):return self._invoke('deliver', *args)
    def attempt_simulation(self):return self._invoke('attempt_simulation')
