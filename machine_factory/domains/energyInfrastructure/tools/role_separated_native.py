"""TEST_ONLY three voting runtimes plus two required non-voting conformance followers."""
import copy
import threading
from native_observation_fanout import RequiredNativeFanout,FIELDS
from prepared_storage_adapter import source_snapshot
from native_boundary_timing import span

VOTERS=('cpp','lsp','scala')
FOLLOWERS=('rust','go')

class RoleSeparatedNative:
    """Publish only a validated common native decision; followers cannot repair voters.

    Member callbacks qualify a simulation only. This trusted local composition is
    not deployed quorum, an operating grant or a sandbox against its owner process.
    """
    def __init__(self,voters,followers,on_failure):
        if (type(voters) is not RequiredNativeFanout or voters.required_members!=VOTERS
                or voters.scope!='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM'):
            raise ValueError('Exact three-voter native group required')
        if not isinstance(followers,dict) or set(followers)!=set(FOLLOWERS) or not callable(on_failure):
            raise ValueError('Both explicit followers and durable failure hook required')
        handles=[*voters._members.values(),*followers.values()]
        if len({id(v) for v in handles})!=5:raise ValueError('Five distinct native handles required')
        self.epoch,self.revision,self.lease_ms=voters.epoch,voters.revision,voters.lease_ms
        if any((m.epoch,m.revision,m.lease_ms)!=(self.epoch,self.revision,self.lease_ms) for m in followers.values()):
            raise ValueError('Follower native grant scope mismatch')
        self.required_members=VOTERS
        self.scope='TEST_ONLY_THREE_VOTERS_WITH_NON_VOTING_FOLLOWERS_NOT_DEPLOYED_QUORUM'
        self._voters,self._followers=voters,dict(followers)
        self._members={**voters._members,**followers}
        self._lock=threading.RLock();self._revoked=False;self._bound=False
        self._failure_hook=on_failure;self._failure_called=False;self._audit=[];self._pins=source_snapshot()
    @property
    def audit(self):
        with self._lock:return copy.deepcopy(self._audit)
    def bind_owner(self,validator):
        with self._lock:
            if self._bound or self._revoked or not callable(validator):raise ValueError('Role-separated owner binding refused')
            try:
                checked=lambda:not self._revoked and validator()
                self._voters.bind_owner(checked)
                for name in FOLLOWERS:self._followers[name].bind_owner(checked)
                self._bound=True
            except BaseException:self._fail();raise
    def revoke(self):
        with self._lock:
            self._revoked=True;errors=[]
            for name,member in [('voters',self._voters),*self._followers.items()]:
                try:member.revoke()
                except BaseException:errors.append(name)
            if errors:raise ValueError('Role-separated revocation failed: '+','.join(errors))
    def _fail(self):
        try:
            if not self._failure_called:
                self._failure_called=True;self._failure_hook()
        finally:self.revoke()
    def close(self):
        with self._lock:
            self._revoked=True;errors=[]
            for name,member in [('voters',self._voters),*self._followers.items()]:
                try:member.close()
                except BaseException:errors.append(name)
            if errors:raise ValueError('Role-separated close failed: '+','.join(errors))
    def _invoke(self,method,*args):
        with self._lock:
            if not self._bound or self._revoked:raise ValueError('Role-separated native group revoked or unbound')
            event={'sequence':len(self._audit)+1,'method':method,'voters':list(VOTERS),'followers':list(FOLLOWERS),
                   'followersVote':False,'voterDecision':None,'followerResults':{},'result':'REFUSED','timing':[]}
            try:
                with span(event['timing'],'source-before'):
                    if source_snapshot()!=self._pins:raise ValueError('Role-separated source package changed')
                with span(event['timing'],'voters'):
                    voted=getattr(self._voters,method)(*args)
                RequiredNativeFanout.validate_for_core(self._voters,voted)
                common={key:voted[key] for key in FIELDS}
                event['voterDecision']=copy.deepcopy(voted)
                for name in FOLLOWERS:
                    with span(event['timing'],name):
                        result=RequiredNativeFanout.validate(getattr(self._followers[name],method)(*args))
                    event['followerResults'][name]=copy.deepcopy(result)
                    if result!=common:raise ValueError('Non-voting follower differs: '+name)
                with span(event['timing'],'source-after'):
                    if source_snapshot()!=self._pins:raise ValueError('Source package changed during native comparison')
                event['result']='AGREES';self._audit.append(event)
                return dict(common)
            except BaseException as error:
                event['errorType']=type(error).__name__;self._audit.append(event)
                self._fail();raise
    def deliver(self,*args):return self._invoke('deliver',*args)
    def attempt_simulation(self):return self._invoke('attempt_simulation')
