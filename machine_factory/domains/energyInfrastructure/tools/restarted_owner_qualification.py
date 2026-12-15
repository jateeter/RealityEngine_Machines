"""TEST_ONLY owner death/restart, committed observations, never continuation dispatch."""
from contextlib import ExitStack
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from authenticated_observation_ingress import AuthenticatedObservationIngress,WriterGrant
from authority_bootstrap import AuthorityBootstrap
from build_role_workers import worker_type
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore,encode
from fenced_storage_adapter import plant_binding
from native_observation_core import NativeObservationCore,build_native_library
from native_observation_fanout import RequiredNativeFanout
from observation_inbox import ObservationInbox,configuration,now
from process_reconciliation import build_request,journal_sha
from projection_tls import session
from role_failure_revocation import revoke_role_scope
from role_separated_native import RoleSeparatedNative,VOTERS,FOLLOWERS
from run_shared_voter_control import TracedNativeMember
from run_sunspec_peer_probe import module,environment,context,pin,pair
from shared_plant_stream import CommittedPlantSnapshot
from simulator_evidence import sign
from writer_authority import WriterAuthority

OWNER_EXIT=79

def owner(request):
    work=Path(request['directory']);work.mkdir(mode=0o700)
    plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
    if request.get('continuationStage')=='ac01-dispatch':
        from ac01_dispatch import capture_snapshot
        snapshot=capture_snapshot(request,plant)
    else:
        snapshot=CommittedPlantSnapshot.capture(plant,expected_journal_sha256=request['journalSHA256'],
            expected_state_sha256=request['stateSHA256'])
    before=plant.export()
    boot=AuthorityBootstrap(Path(request['bootstrapPath']),request['bootstrapSHA256'],Path(request['authorityDirectory']))
    pki=module('restart_pki',Path(request['ciRoot'])/'scripts/lib/re_pki.py')
    tls=module('restart_tls',Path(request['localaiRoot'])/'services/api/core/lane_tls.py')
    trace=[];members={};group=None
    with ExitStack() as stack,environment({'RE_PKI_DIR':request['pkiDirectory']}),build_native_library(Path(request['cppRoot'])) as (library,provenance):
        collector_name='continuation-collector' if request.get('continuationStage') else 'restart-collector'
        if request.get('continuationStage')=='crash':collector_name='native-crash-collector'
        if request.get('continuationStage')=='refusal':collector_name='refusal-collector'
        if request.get('continuationStage')=='refusal-recovery':collector_name='refusal-recovery-collector'
        if request.get('continuationStage')=='protection-fault':collector_name='protection-fault-collector'
        if request.get('continuationStage')=='ac01-dispatch':collector_name='ac01-collector'
        meter,collector,server=[pki.paths(n) for n in ('meter',collector_name,'native-owner')]
        mp,cp=pin(meter['cert']),pin(collector['cert']);certificate=Path(meter['cert']).read_text()
        profile=json.loads((Path(request['ciRoot'])/'config/transport-profile.json').read_text())
        stack.enter_context(session(pki.paths('projection'),collector,profile))
        inbox=ObservationInbox.create(work/'inbox',configuration(mp,30000,simulator_epoch=request['epoch'],reading_profile='REF01_COUPLED' if request.get('ac01ElectricalCoupling') else 'REF01_STORAGE'))
        scope=WriterGrant.scope_for(inbox);boot.admin().enroll_test_only(scope)
        grant=WriterGrant.issue_test_only(inbox,boot.scoped_ingress(scope),lease_ms=1000)
        continuation_plan=None
        try:
            cpp_core=NativeObservationCore(library,grant,operating_service=request.get('ac01OperatingService',False))
            members['cpp']=TracedNativeMember('cpp',cpp_core,trace)
            service=None;service_proof=None
            if request.get('ac01OperatingService'):
                from operating_service import OperatingServiceSession
                service=OperatingServiceSession(Path(request['ac01OperatingServiceDirectory']),cpp_core,grant,plant_binding(plant))
                try:service.require_active()
                except ValueError as error:
                    if str(error)!='Operating Source is not active':raise
                else:raise ValueError('Operating Source was active before authenticated ingress')
            for name in ('lsp','scala','rust','go'):
                material=pki.paths(name)
                env={**os.environ,'RE_FREE_PORTS':'true','RE_TLS_CERT':str(material['cert']),
                    'RE_TLS_KEY':str(material['key']),'RE_TLS_CA':str(material['ca']),'RE_TLS_CRL':str(material['crl']),
                    'ASDF_OUTPUT_TRANSLATIONS':f'(:output-translations (t ("{work}/fasl/" :implementation)) :ignore-inherited-configuration)'}
                actual=worker_type(name,grant,server,material,context(tls,server,True),profile,
                    work/('native-'+name),request['commands'][name],env,control_fence=True)
                members[name]=TracedNativeMember(name,actual,trace)
            if request.get('completeVotingProfile'):
                from ac01_complete_native import CompleteNativeGroup,voting_set,PROFILE
                if (request['completeVotingProfile']!=PROFILE or request.get('continuationStage')!='ac01-dispatch'
                        or not request.get('ac01OperatingService') or request.get('die')
                        or request.get('prior') or request.get('quarantine')):
                    raise ValueError('Exact complete nominal owner profile required')
                group=CompleteNativeGroup(voting_set(request['ciRoot']),members,
                    lambda:revoke_role_scope(grant),request['completeReviewExpiresAtMs'])
            else:
                group=RoleSeparatedNative(RequiredNativeFanout(VOTERS,{k:members[k] for k in VOTERS},
                    scope='TEST_ONLY_THREE_RUNTIME_AGREEMENT_NOT_DEPLOYED_QUORUM'),
                    {k:members[k] for k in FOLLOWERS},lambda:revoke_role_scope(grant))
            ingress=AuthenticatedObservationIngress(inbox,grant,group)
            cold=group.attempt_simulation()
            if cold['simulationInvoked'] or cold['simulationCallbacks']!=0:raise ValueError('Restart restored native permission')
            continuation_plan=None;continuation=None
            if request.get('continuationStage'):
                if request.get('prior') or request.get('quarantine'):raise ValueError('Continuation requires its separate explicit origin')
                from restarted_continuation import prepare_owner,complete_owner
                continuation_plan=prepare_owner(request,plant,snapshot,grant,work,pki,tls,collector,before_exit=stack.close)
            block=bytes.fromhex(snapshot.body['qualificationBlockHex'])
            observed=now()
            received,served,error,server_error=pair(context(tls,meter,True),context(tls,collector),mp,cp,block,
                lambda port:inbox.poll(port,context(tls,collector)))
            if error or server_error or not served['readServed'] or served['writeApplied']:raise ValueError('Restart acquisition failed')
            sequence=received['sequence'];snapshot.verify_meter(inbox.receipt(sequence)['readback']['blockHex'])
            statement={'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE',
                'configurationSHA256':inbox.config_digest,'serverCertificateSHA256':mp,'epoch':grant.epoch,
                'sequence':sequence,'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,
                'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1',
                'blockSHA256':hashlib.sha256(block).hexdigest()}
            evidence=sign(statement,meter['key'])
            stale=None
            if request.get('prior'):
                prior=request['prior'];old=CommandIntentStore(Path(prior['ledgerDirectory']),prior['writerRevision'])
                authority=WriterAuthority(Path(request['authorityDirectory']),boot.authority_id)
                if authority.is_active(prior['enrollmentId'],prior['scope']):raise ValueError('Dead owner not quarantined')
                old_inbox=ObservationInbox(Path(prior['inboxDirectory']),prior['inboxConfiguration'])
                try:WriterGrant.issue_test_only(old_inbox,boot.scoped_ingress(prior['scope']),lease_ms=1000)
                except ValueError as error:old_enrollment_reason=str(error)
                else:raise ValueError('Dead owner scope regranted')
                # Exercise the authenticated ingress, then permanently retire this
                # negative-test enrollment. A rejected frame must never qualify it.
                if not grant.durable_active() or time.monotonic()>=grant.expires_monotonic:
                    raise ValueError('Fresh negative-test grant expired before stale-frame probe')
                try:ingress.deliver(sequence,prior['evidence'],certificate)
                except ValueError as error:old_frame_reason=str(error)
                else:raise ValueError('Old signed frame qualified the restarted owner')
                if old_frame_reason!='Simulator statement identity/configuration mismatch':
                    raise ValueError('Stale-frame refusal was not the epoch/configuration boundary')
                if grant.durable_active() or not group._revoked:raise ValueError('Stale ingress did not revoke')
                if old.inspect()!=prior['intent']:raise ValueError('Old pending command changed')
                stale={'oldFrame':'REFUSED','oldFrameReason':old_frame_reason,'oldEnrollment':'REFUSED',
                    'oldEnrollmentReason':old_enrollment_reason,'oldIntent':old.inspect(),'negativeScopeRevoked':True}
                result={'result':'PASS','pid':os.getpid(),'negative':stale,'trace':trace,'audit':group.audit,
                    'journalSHA256':journal_sha(plant.export())}
            else:
                delivery=ingress.deliver(sequence,evidence,certificate)
                decision=delivery['nativeResult']
                if not decision['simulationInvoked'] or decision['simulationCallbacks']!=1:raise ValueError('Fresh native qualification refused')
                if continuation_plan is not None:
                    crash_context=None
                    if request.get('continuationStage') in ('crash','refusal','protection-fault'):
                        crash_context={'cold':cold,'qualification':delivery,'signedEvidence':evidence,'certificate':certificate,
                            'meterReceipt':inbox.receipt(sequence),'snapshot':snapshot.body,'trace':trace,
                            'workerPids':{n:members[n]._process.pid for n in ('lsp','scala','rust','go')},
                            'inboxDirectory':str(inbox.path.parent),'inboxConfiguration':inbox.config}
                    if service:service.begin(continuation_plan['profile'])
                    continuation=complete_owner(continuation_plan,group,grant,request,context=crash_context);ledger=continuation_plan['ledger']
                    if service:
                        service.complete(continuation_plan['profile'],plant,ledger);service_proof=service.retire()
                else:
                    ledger=CommandIntentStore.create(work/'intent',grant.revision())
                    record={'plantBindingSHA256':plant_binding(plant),'command':{'id':'restart-observation-pending',
                        'storagePowerKw':'-1','expectedStateSHA256':snapshot.body['stateSHA256']}}
                    if request['die']:ledger.reserve(record)
                if request.get('quarantine'):
                    prior=request['quarantine'];old=CommandIntentStore(Path(prior['ledgerDirectory']),prior['writerRevision'])
                    if old.inspect()!=prior['intent'] or old.inspect()['state']!='PENDING':raise ValueError('Pending intent lost')
                    for candidate in (old.command(),record):
                        try:old.reserve(candidate)
                        except ValueError:pass
                        else:raise ValueError('Old pending slot reused')
                    try:CommandIntentStore(Path(prior['ledgerDirectory']),grant.revision())
                    except ValueError:pass
                    else:raise ValueError('Old intent accepted new owner')
                result={'result':'PASS','pid':os.getpid(),'parentPid':os.getppid(),'cold':cold,'delivery':delivery,
                    'snapshot':snapshot.body,'snapshotSHA256':snapshot.digest,'scope':scope,'enrollmentId':grant.enrollment_id,
                    'writerRevision':grant.revision(),'inboxDirectory':str(work/'inbox'),'inboxConfiguration':inbox.config,'evidence':evidence,
                    'ledgerDirectory':str(work/'intent'),'intent':ledger.inspect(),'trace':trace,'audit':group.audit,
                    'workerPids':{n:members[n]._process.pid for n in ('lsp','scala','rust','go')},
                    'nativeBuild':provenance,'journalSHA256':journal_sha(plant.export()),
                    'commandDispatched':bool(continuation and continuation['commandDispatched']),
                    'capabilityMinted':bool(continuation and continuation['capabilityMinted']),
                    'continuation':continuation,'followersVote':False,'operatingService':service_proof}
            if request.get('completeVotingProfile'):
                result['votingProfile']=request['completeVotingProfile']
                result['voters']=list(group.required_members);result['followers']=[]
                result.pop('followersVote',None)
            if request.get('continuationStage') not in ('commit','refusal-recovery','ac01-dispatch') and plant.export()!=before:
                raise ValueError('Observation-only restart mutated plant')
            path=work/'result.json';path.write_text(json.dumps(result,indent=2)+'\n');path.chmod(0o600)
            if request['die']:
                # Stop the auxiliary projection listener, which is not an owner
                # connection worker. Native handles/sockets get no cleanup.
                stack.close()
                os._exit(OWNER_EXIT)
            return result
        except BaseException as error:
            # Retain actual decisions before cleanup, including failed checkpoints.
            # No capability, key material, signed frame or retry instruction.
            diagnostic={'kind':'TEST_ONLY_NATIVE_BOUNDARY_FAILURE','errorType':type(error).__name__,
                'error':str(error),'atMonotonicNs':time.monotonic_ns(),'grantExpired':time.monotonic()>=grant.expires_monotonic,
                'trace':trace,'audit':[] if group is None else group.audit}
            if continuation_plan is not None:
                diagnostic['transactionAudit']=continuation_plan['adapter'].transaction_audit
                diagnostic['boundaryTiming']=continuation_plan['adapter'].boundary_timing
                diagnostic['commandTiming']=getattr(continuation_plan['adapter'],'command_timing',None)
            path=work/'failure-timing.json';path.write_text(json.dumps(diagnostic,indent=2)+'\n');path.chmod(0o600)
            raise
        finally:
            if group is not None:group.close()
            else:
                for member in members.values():member.close()

def spawn_owner(request):
    work=Path(request['directory']);log=work.parent/(work.name+'.log')
    with log.open('w') as stream:
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--owner'],input=json.dumps(request),
            stdout=stream,stderr=subprocess.STDOUT,text=True,timeout=240)
    expected=OWNER_EXIT if request['die'] else 0
    if child.returncode!=expected:raise ValueError('Restart owner failed; inspect '+str(log))
    result=json.loads((work/'result.json').read_text())
    if result['pid']==os.getpid():raise ValueError('Fresh owner process missing')
    return result

def wait_workers_dead(pids):
    for _ in range(100):
        alive=[]
        for pid in pids.values():
            check=subprocess.run(['/bin/ps','-p',str(pid),'-o','stat='],capture_output=True,text=True)
            if check.returncode==0 and not check.stdout.strip().startswith('Z'):alive.append(pid)
        if not alive:return
        time.sleep(.1)
    raise ValueError('Dead owner workers did not terminate on connection loss')

def run_restart_qualification(report,run,work,commands,args):
    run,work=Path(run),Path(work);work.mkdir(mode=0o700)
    durable=build_request(report,run)
    plant=DurableStorageStore(Path(durable['plantDirectory']),durable['runId']);before=plant.export()
    # The earlier completed owner is explicitly retired; persistence is not a lease.
    authority=WriterAuthority(Path(durable['authorityDirectory']),json.loads((run/'bootstrap.json').read_text())['authorityId'])
    authority.revoke(durable['new']['enrollmentId'])
    common={k:durable[k] for k in ('plantDirectory','runId','journalSHA256','bootstrapPath','bootstrapSHA256','authorityDirectory')}
    common.update({'stateSHA256':plant.state_token()['expectedStateSHA256'],'commands':commands,
        'cppRoot':str(args.cpp_root),'ciRoot':str(args.ci_root),'localaiRoot':str(args.localai_root),'pkiDirectory':str(run/'pki')})
    # The preceding negative transport suite intentionally revoked collector.
    # Keep that CRL intact and issue a separate task-owned restart identity.
    pki=module('restart_supervisor_pki',args.ci_root/'scripts/lib/re_pki.py')
    with environment({'RE_PKI_DIR':str(run/'pki')}):pki.issue('restart-collector','client',[],[],None)
    first=spawn_owner({**common,'directory':str(work/'before-death'),'epoch':'restart.before-death','die':True})
    wait_workers_dead(first['workerPids']);authority.revoke(first['enrollmentId'])
    negative=spawn_owner({**common,'directory':str(work/'stale-frame'),'epoch':'restart.stale-frame','die':False,'prior':first})
    fresh=spawn_owner({**common,'directory':str(work/'fresh-owner'),'epoch':'restart.fresh-owner','die':False,'quarantine':first})
    if (len({first['pid'],negative['pid'],fresh['pid'],os.getpid()})!=4
            or first['writerRevision']==fresh['writerRevision'] or set(first['workerPids'].values())&set(fresh['workerPids'].values())
            or any(e['result']!='AGREES' for e in fresh['audit']) or len(fresh['audit'])!=2
            or first['intent']['state']!='PENDING' or fresh['intent'] is not None
            or plant.export()!=before or fresh['journalSHA256']!=common['journalSHA256']):
        raise ValueError('Restart native scope, parity or read-only state differs')
    for label in ('old','new'):
        entry=durable[label]
        if CommandIntentStore(Path(entry['ledgerDirectory']),entry['writerRevision']).inspect()!=entry['intent']:
            raise ValueError('Restart changed a previously reconciled intent')
    authority.revoke(fresh['enrollmentId'])
    result={'result':'PASS','kind':'TEST_ONLY_COMMITTED_PLANT_RESTART_OBSERVATION_QUALIFICATION',
        'ownerExitCode':OWNER_EXIT,'deadOwnerPid':first['pid'],'freshOwnerPid':fresh['pid'],
        'deadWorkersTerminated':True,'freshWorkerPids':fresh['workerPids'],'freshColdDecision':fresh['cold'],
        'freshDelivery':fresh['delivery'],'staleScopeChecks':negative['negative'],'journalSHA256':common['journalSHA256'],
        'snapshotSHA256':fresh['snapshotSHA256'],'plantUnchanged':True,'oldPendingPreserved':True,
        'voters':list(VOTERS),'followers':list(FOLLOWERS),'followersVote':False,
        'freshNativeObservationQualified':True,'fullRestartedOwnerControlQualified':False,
        'nativeLeaseRestored':False,'capabilityRestored':False,'commandDispatched':False,'domainAdmission':False}
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    if sys.argv[1:]!=['--owner']:raise ValueError('Explicit TEST_ONLY owner mode required')
    raw=sys.stdin.buffer.read(262145)
    if len(raw)>262144:raise ValueError('Restart owner request exceeds bound')
    owner(json.loads(raw))
