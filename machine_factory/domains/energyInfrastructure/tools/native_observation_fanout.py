"""TEST_ONLY all-required in-process native fanout; not cross-engine voting quorum."""
import json
import re
import threading

FIELDS={'ingested','simulationInvoked','reason','simulationCallbacks','nativePeCoreSourceRegistered','acceptedDomainSourceActivationPerformed','controlAction','behavioralCasesRun'}


class RequiredNativeFanout:
    def __init__(self, required_members, members, scope="LOCAL_CPP_ALL_REQUIRED_NOT_VOTING_QUORUM"):
        if (not isinstance(required_members,(list,tuple)) or not 2<=len(required_members)<=16 or
                any(not isinstance(k,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',k) for k in required_members) or
                len(set(required_members))!=len(required_members) or not isinstance(members,dict) or set(members)!=set(required_members)):
            raise ValueError('Explicit exact required-member set needed')
        if len({id(v) for v in members.values()})!=len(members):
            raise ValueError('Native member handles must be distinct')
        if scope not in {'LOCAL_CPP_ALL_REQUIRED_NOT_VOTING_QUORUM','TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM'}:
            raise ValueError('Unknown native fanout scope')
        if scope=='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM' and tuple(required_members)!=('cpp','lsp','scala'):
            raise ValueError('Three-runtime scope requires the exact voting-runtime names/order')
        self.scope=scope
        self.required_members=tuple(required_members)
        self._members=dict(members);self._lock=threading.RLock();self._revoked=False;self._bound=False
        first=self._members[self.required_members[0]]
        self.epoch,self.revision,self.lease_ms=first.epoch,first.revision,first.lease_ms
        if any((v.epoch,v.revision,v.lease_ms)!=(self.epoch,self.revision,self.lease_ms) for v in self._members.values()):
            raise ValueError('Native member grant scopes disagree')

    def bind_owner(self, validator):
        with self._lock:
            if self._bound or self._revoked:raise ValueError('Fanout cannot be rebound')
            try:
                for key in self.required_members:self._members[key].bind_owner(lambda:not self._revoked and validator())
                self._bound=True
            except BaseException:
                self.revoke();raise

    def revoke(self):
        with self._lock:
            self._revoked=True
            failures=[]
            for key in self.required_members:
                try:self._members[key].revoke()
                except BaseException:failures.append(key)
            if failures:raise ValueError('Native member revocation failed: '+','.join(failures))

    @staticmethod
    def validate(result):
        if not isinstance(result,dict) or set(result)!=FIELDS or len(json.dumps(result))>4096:
            raise ValueError('Invalid native member result')
        for key in ['ingested','simulationInvoked','nativePeCoreSourceRegistered','acceptedDomainSourceActivationPerformed']:
            if type(result[key]) is not bool:raise ValueError('Invalid native member boolean')
        if (type(result['simulationCallbacks']) is not int or result['simulationCallbacks']<0 or
                not isinstance(result['reason'],str) or not 1<=len(result['reason'])<=120 or
                result['nativePeCoreSourceRegistered'] is not True or result['acceptedDomainSourceActivationPerformed'] is not False or
                result['controlAction']!='DENY' or type(result['behavioralCasesRun']) is not int or result['behavioralCasesRun']!=0):
            raise ValueError('Native member authority/result mismatch')
        return result

    @staticmethod
    def validate_for_core(core,result):
        if type(core) is not RequiredNativeFanout:
            return RequiredNativeFanout.validate(result)
        fields=FIELDS|{'requiredMembers','memberResults','fanoutScope'}
        if not isinstance(result,dict) or set(result)!=fields or len(json.dumps(result))>65536:
            raise ValueError('Invalid native fanout envelope')
        if (result['requiredMembers']!=list(core.required_members) or result['fanoutScope']!=core.scope
                or not isinstance(result['memberResults'],dict)
                or set(result['memberResults'])!=set(core.required_members)):
            raise ValueError('Native fanout scope/member coverage mismatch')
        common={key:result[key] for key in FIELDS}
        RequiredNativeFanout.validate(common)
        for name in core.required_members:
            if RequiredNativeFanout.validate(result['memberResults'][name])!=common:
                raise ValueError('Native fanout member differs from command decision')
        return result

    def close(self):
        self._revoked=True
        failures=[]
        for name in self.required_members:
            try:self._members[name].close()
            except BaseException:failures.append(name)
        if failures:raise ValueError('Native member close failed: '+','.join(failures))

    def _invoke(self, method, *args):
        with self._lock:
            if self._revoked or not self._bound:raise ValueError('Fanout is revoked or unbound')
            results={}
            try:
                for key in self.required_members:
                    result=self.validate(getattr(self._members[key],method)(*args))
                    if method=='deliver' and not result['ingested']:raise ValueError('Required native member refused delivery')
                    results[key]=dict(result)
                common=results[self.required_members[0]]
                if any(result!=common for result in results.values()):raise ValueError('Required native member results disagree')
                return {**common,'requiredMembers':list(self.required_members),'memberResults':results,'fanoutScope':self.scope}
            except BaseException:
                self.revoke();raise

    def deliver(self, *args):return self._invoke('deliver',*args)
    def attempt_simulation(self):return self._invoke('attempt_simulation')
