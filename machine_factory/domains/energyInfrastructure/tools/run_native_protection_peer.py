#!/usr/bin/env python3
"""Actual pinned-mTLS signed sensors -> protection -> current C++ command gate."""
import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import time
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from authority_bootstrap import AuthorityBootstrap
from command_intent_store import CommandIntentStore
from durable_protection import DurableProtection
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from native_observation_core import NativeObservationCore, build_native_library
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from protected_storage_adapter import ProtectedStorageAdapter
from prepared_storage_adapter import PreparedProtectedStorageAdapter
from protection_tls_peer import pair as sensor_pair, fetch, REQUEST
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair as meter_pair
from scoped_simulation_command import ScopedSimulationCommand, prepare_initialized_ramp, prepare_recovery_ramp
from signed_protection_source import SignedProtectionSource
from simulator_evidence import sign
from writer_authority import WriterAuthority
from shared_plant_stream import SharedPlantSnapshot, project_shared_journal
from shared_control_failures import AUTHORITY_CASES
from shared_follower_faults import FOLLOWER_CASES
from joint_authority_faults import JOINT_EXTRA_CASES
from joint_command_scope import CROSS_SCOPE_CASE,remember,borrow
from held_command_faults import HELD_CASES,specification
from known_rollback_recovery import RECOVERY_CASE,RECOVERY_COMMAND,remember_rollback,reopen_rollback,recovery_receipt,probe_pending_quarantine,probe_acknowledged_restart


def clock(): return int(time.time()*1000)


def run(cpp, ci, localai, initialized=False, output=None, shared_stream=False, core_factory=None, extra_cases=(), before_dispatch=None, warmup_qualification=False, isolated_native_scopes=False):
    if type(isolated_native_scopes) is not bool or isolated_native_scopes and (core_factory is None or not initialized or not shared_stream or extra_cases not in (FOLLOWER_CASES,JOINT_EXTRA_CASES)):raise ValueError('Isolated follower command scopes require the explicit initialized shared profile')
    if type(warmup_qualification) is not bool or warmup_qualification and core_factory is None:
        raise ValueError('Qualification warmup requires an explicit native test factory')
    if extra_cases not in [(),('native-worker-loss',),('native-worker-loss',)+AUTHORITY_CASES,FOLLOWER_CASES,JOINT_EXTRA_CASES] or (extra_cases and (core_factory is None or not callable(before_dispatch))):
        raise ValueError('Explicit trusted native command-boundary fixture required')
    if core_factory is not None and not callable(core_factory):
        raise ValueError("Trusted local core factory required")
    if type(shared_stream) is not bool or shared_stream and not initialized:
        raise ValueError("Shared stream requires initialized storage")
    if type(initialized) is not bool:
        raise ValueError("Explicit initialized mode required")
    if output is not None:
        output = Path(output).resolve()
        if output.exists() or output.is_relative_to(ROOT):
            raise ValueError("New private output outside source package required")
        output.mkdir(mode=0o700)
    source_manifest = hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest()
    pki = module('native_sensor_pki', ci/'scripts/lib/re_pki.py')
    tls = module('native_sensor_tls', localai/'services/api/core/lane_tls.py')
    normal = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    with (tempfile.TemporaryDirectory(prefix='TEST_ONLY_native_sensor_') if output is None else nullcontext(str(output))) as td:
        work = Path(td)
        with environment({'RE_PKI_DIR': str(work/'pki'), 'INSTANCE_CLOCK_DIR': str(work/'clocks'), 'INSTANCE_KLINE_DIR': str(work/'klines')}), build_native_library(cpp) as (library, provenance):
            pki.init()
            for name, role in [('meter','server'), ('sensor','server'), ('projection','server'), ('collector','client'), ('other','client')]:
                pki.issue(name, role, [], ['127.0.0.1'] if role == 'server' else [], None)
            if shared_stream: pki.issue('factor','server',[],['127.0.0.1'],None)
            meter, sensor, projection, collector, other = [pki.paths(n) for n in ['meter','sensor','projection','collector','other']]
            meter_server, sensor_server, client = context(tls, meter, True), context(tls, sensor, True), context(tls, collector)
            mp, sp, cp = pin(meter['cert']), pin(sensor['cert']), pin(collector['cert'])
            certificate = Path(sensor['cert']).read_text()
            profile = json.loads((ci/'config/transport-profile.json').read_text())
            authority = WriterAuthority.create_test_only(work/'authority')
            bootpath = work/'bootstrap.json'
            bootpin = AuthorityBootstrap.provision_test_only(bootpath, authority)
            bootstrap = AuthorityBootstrap(bootpath, bootpin, authority.path.parent)
            transports, outcomes = [], {}
            with session(projection, collector, profile):
                inbox = ObservationInbox.create(work/'inbox', configuration(mp, 30000, simulator_epoch='native.protection.1',reading_profile='REF01_STORAGE' if shared_stream else 'DEFAULT'))
                scope = WriterGrant.scope_for(inbox)
                bootstrap.admin().enroll_test_only(scope)
                grant = WriterGrant.issue_test_only(inbox, bootstrap.scoped_ingress(scope), lease_ms=1000)
                core = NativeObservationCore(library,grant) if core_factory is None else None
                runtime_members=['cpp'];runtime_scope='SINGLE_CPP_TEST_ONLY_NOT_DEPLOYED_QUORUM'
                try:
                    ingress = AuthenticatedObservationIngress(inbox,grant,core) if core is not None else None
                    def acquire(block=normal):
                        observed = now()
                        receipt, served, error, se = meter_pair(meter_server, client, mp, cp, block, lambda port: inbox.poll(port, client))
                        if error or se: raise ValueError('Native acquisition failed')
                        stored_receipt=inbox.receipt(receipt['sequence'])
                        if stored_receipt['readback']['blockHex'] != block.hex(): raise ValueError('Acquired native meter bytes differ')
                        statement = {'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':inbox.config_digest,'serverCertificateSHA256':mp,'epoch':grant.epoch,'sequence':receipt['sequence'],'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
                        delivered=ingress.deliver(receipt['sequence'], sign(statement, meter['key']), Path(meter['cert']).read_text())
                        return {'receipt':stored_receipt,'signedStatement':statement,'delivery':delivered}
                    prior_command=None;rollback_origin=None
                    for case in ['healthy', 'signed-late-fault', 'tampered-signature', 'replayed-sample',*extra_cases]:
                        if isolated_native_scopes:
                            inbox=ObservationInbox.create(work/(case+'-inbox'),configuration(mp,30000,simulator_epoch='joint.'+case,reading_profile='REF01_STORAGE'))
                            scope=WriterGrant.scope_for(inbox);bootstrap.admin().enroll_test_only(scope)
                            grant=WriterGrant.issue_test_only(inbox,bootstrap.scoped_ingress(scope),lease_ms=1000)
                        selector = None
                        if initialized:
                            raw = (ROOT/'assets/storage-device-opening-profile.json').read_bytes()
                            selector = {'kind':'TEST_ONLY_REPLAY_BOUND_INITIALIZATION',
                                        'profilePath':'assets/storage-device-opening-profile.json',
                                        'profileSHA256':hashlib.sha256(raw).hexdigest()}
                        plant = reopen_rollback(rollback_origin) if case==RECOVERY_CASE else DurableStorageStore.create(work/(case+'-plant'), 'synthetic.'+case, selector)
                        opening = plant.observe()
                        binding = plant_binding(plant)
                        relay = DurableProtection.create(work/(case+'-relay'), binding)
                        source = SignedProtectionSource.create(work/(case+'-source'), sp, binding, case)
                        ledger = CommandIntentStore.create(work/(case+'-intent'), grant.revision())
                        state = plant.state_token()['expectedStateSHA256']
                        shared=SharedPlantSnapshot.capture(plant) if shared_stream else None
                        if shared is not None and shared.body['stateSHA256']!=state: raise ValueError('Shared capture state changed')
                        before = plant.export(); sequence = [0]; first = [None]
                        def producer():
                            sequence[0] += 1
                            sample = {'observedAtMs':clock(),'stateSHA256':state,'quality':'GOOD','voltageV':'230','frequencyHz':'61' if case=='signed-late-fault' and sequence[0]==2 else '60','storedEnergyKWh':opening['storedEnergyKWh'],'storagePowerKw':'-4' if initialized else '0','pccImportKw':'6' if initialized else '2','controllerAvailable':True,'communicationsAvailable':True}
                            if shared is not None:
                                sample=shared.protection_sample(clock())
                                if case=='signed-late-fault' and sequence[0]==2: sample['frequencyHz']='61'
                                shared.verify_protection(sample)
                            statement = {'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_PROTECTION_SAMPLE','plantBindingSHA256':binding,'epoch':case,'sequence':sequence[0],'profileSHA256':source.config['sourcePins']['assets/generic-protection-profile.json'],'calibrationRevision':source.config['calibrationRevision'],'clockUncertaintyMs':10,'sample':sample}
                            evidence = sign(statement, sensor['key'])
                            if case=='tampered-signature': evidence['statement']['sample']['voltageV']='240'
                            if case=='replayed-sample' and first[0] is not None: return first[0]
                            first[0] = evidence
                            return evidence
                        def supplier():
                            received, served = sensor_pair(sensor_server, client, sp, cp, producer)
                            if not served['readServed'] or served['writeApplied']: raise ValueError('Sensor peer scope invalid')
                            transports.append({'client':received['transport'],'server':served['transport']})
                            if shared is not None: shared.verify_protection(received['evidence']['statement']['sample'])
                            return received['evidence']
                        adapter = (PreparedProtectedStorageAdapter if initialized else ProtectedStorageAdapter)(plant, relay, source.provider(supplier, certificate, clock), clock,
                                    lambda: grant.authority.execution_fence(grant.enrollment_id, grant.scope()))
                        command_profile = (prepare_recovery_ramp(adapter,state) if case==RECOVERY_CASE else prepare_initialized_ramp(adapter, state)) if initialized else "LEGACY_DISCHARGE"
                        if initialized: adapter.prepare(command_profile.command())
                        cold=None
                        if core_factory is not None:
                            grant=WriterGrant.issue_test_only(inbox,bootstrap.scoped_ingress(scope),lease_ms=1000)
                            core=core_factory(library,grant,work,pki,tls,profile)
                            runtime_members=list(core.required_members);runtime_scope=core.scope
                            ingress=AuthenticatedObservationIngress(inbox,grant,core)
                            cold=core.attempt_simulation()
                            if cold['simulationInvoked'] or cold['simulationCallbacks']!=0:
                                raise ValueError('Fresh scenario native workers restored permission')
                        block=bytes.fromhex(shared.body['qualificationBlockHex']) if shared is not None else normal
                        warmup=None
                        if warmup_qualification:
                            first_qualification=acquire(block)
                            time.sleep(1.05)
                            expired=core.attempt_simulation()
                            if expired['simulationInvoked'] or expired['simulationCallbacks']!=first_qualification['delivery']['nativeResult']['simulationCallbacks']:
                                raise ValueError('Warmup native lease did not expire without a callback')
                            if plant.export()!=before:raise ValueError('Qualification warmup mutated plant')
                            warmup={'qualification':first_qualification,'expiredDecision':expired,'plantUnchanged':True}
                        qualification=acquire(block)
                        if shared is not None: shared.verify_meter(qualification['receipt']['readback']['blockHex'])
                        injected=None if before_dispatch is None else before_dispatch(case,core)
                        gateway = ScopedSimulationCommand(core, grant, state, intent_store=ledger, persistent_adapter=adapter,
                                                          command_profile=command_profile)
                        presented=gateway.capability()
                        if case==CROSS_SCOPE_CASE:presented,injected=borrow(prior_command,gateway,grant)
                        try: result = gateway.execute(presented)
                        except (OSError,ValueError):
                            diagnostic={'kind':'TEST_ONLY_REFUSED_COMMAND_TIMING','case':case,
                                'commandDeadlineExpired':time.monotonic()>=gateway._deadline,
                                'grantExpired':time.monotonic()>=grant.expires_monotonic,
                                'atMonotonicNs':time.monotonic_ns(),
                                'commandTiming':getattr(adapter,'command_timing',None),
                                'boundaryTiming':getattr(adapter,'boundary_timing',[]),
                                'transactionAudit':getattr(adapter,'transaction_audit',[])}
                            path=work/(case+'-command-diagnostic.json')
                            path.write_text(json.dumps(diagnostic,indent=2)+'\n');path.chmod(0o600)
                            if case in ('healthy',RECOVERY_CASE):
                                try:after_refusal=core.attempt_simulation()
                                except (OSError,ValueError) as error:after_refusal={'refused':True,'errorType':type(error).__name__}
                                diagnostic={'commandDeadlineExpired':time.monotonic()>=gateway._deadline,
                                            'grantExpired':time.monotonic()>=grant.expires_monotonic,
                                            'nativeAfterRefusal':after_refusal,
                                            'protectionResults':adapter.protection_results,
                                            'plantUnchanged':plant.export()==before,'intent':ledger.inspect()}
                                failure=work/'failure.json'
                                failure.write_text(json.dumps(diagnostic,indent=2)+'\n');failure.chmod(0o600)
                                raise
                            current_intent=ledger.inspect()
                            if plant.export()!=before or (current_intent is not None if case==CROSS_SCOPE_CASE else current_intent['state']!='PENDING'):
                                raise ValueError('Rejected command changed plant or acknowledgement')
                            if case==CROSS_SCOPE_CASE:
                                if (gateway.adapter_calls!=0 or sequence[0]!=0 or not injected or core._revoked
                                        or not grant.durable_active() or time.monotonic()>=gateway._deadline):
                                    raise ValueError('Cross-scope refusal was confounded with native or owner failure')
                                for replay in [presented,gateway.capability()]:
                                    try:gateway.execute(replay)
                                    except ValueError:pass
                                    else:raise ValueError('Consumed cross-scope capability accepted')
                                if gateway.adapter_calls!=0 or sequence[0]!=0 or ledger.inspect() is not None or plant.export()!=before:
                                    raise ValueError('Cross-scope replay reserved intent or changed plant')
                                outcomes[case]={'result':'REFUSED','plantUnchanged':True,'adapterCalls':0,'sensorReads':0,
                                                'intent':'NOT_RESERVED','injection':injected,'fanoutRevoked':False,'durableOwnerActive':True,
                                                'capabilityReplay':'REFUSED','ownCapabilityAfterRefusal':'REFUSED','commandRetried':False}
                            elif case in HELD_CASES:
                                _,trigger,reads=specification(case)
                                if (gateway.adapter_calls!=1 or sequence[0]!=reads or source.inspect()['sequence']!=reads
                                        or not injected or injected['ownerChecks']!=trigger or not injected['revocationPerformed']
                                        or not core._revoked or grant.durable_active() or relay.snapshot()['position']!='CLOSED'):
                                    raise ValueError('Held authority fault missed the protected native boundary')
                                reopened_authority=WriterAuthority(authority.path.parent,authority.authority_id)
                                if reopened_authority.is_active(grant.enrollment_id,grant.scope()):raise ValueError('Held revocation lost after plant rollback')
                                try:WriterGrant.issue_test_only(inbox,bootstrap.scoped_ingress(scope),lease_ms=1000)
                                except ValueError:pass
                                else:raise ValueError('Held revoked scope regranted')
                                try:gateway.execute(gateway.capability())
                                except ValueError:pass
                                else:raise ValueError('Held revoked command replay accepted')
                                if gateway.adapter_calls!=1 or sequence[0]!=reads or plant.export()!=before or ledger.inspect()['state']!='PENDING':
                                    raise ValueError('Held command replay changed plant or intent')
                                outcomes[case]={'result':'REFUSED','plantUnchanged':True,'adapterCalls':1,'sensorReads':reads,
                                                'acceptedSensorSequence':source.inspect()['sequence'],'intent':'PENDING','injection':injected,
                                                'transactionAudit':adapter.transaction_audit,'breaker':relay.snapshot()['position'],
                                                'fanoutRevoked':True,'durableOwnerActive':False,'reopenedOwnerActive':False,
                                                'regrant':'REFUSED','capabilityReplay':'REFUSED','commandRetried':False}
                            elif case in FOLLOWER_CASES:
                                if gateway.adapter_calls!=0 or sequence[0]!=0 or not injected or not core._revoked or grant.durable_active():
                                    raise ValueError('Follower fault did not refuse and durably revoke before plant entry')
                                if case=='native-follower-loss' and injected.get('exitCode',0)==0:raise ValueError('Follower loss was not injected')
                                if case=='native-follower-divergence' and (injected.get('signedObservation') is not False or injected['nativeResult']['simulationInvoked']):raise ValueError('Differing native source fixture mismatch')
                                try:WriterGrant.issue_test_only(inbox,bootstrap.scoped_ingress(scope),lease_ms=1000)
                                except ValueError:pass
                                else:raise ValueError('Failed follower scope regranted')
                                try:gateway.execute(gateway.capability())
                                except ValueError:pass
                                else:raise ValueError('Follower-fault capability replay accepted')
                                if gateway.adapter_calls!=0 or plant.export()!=before or ledger.inspect()['state']!='PENDING':raise ValueError('Follower-fault replay changed plant or intent')
                                outcomes[case]={'result':'REFUSED','plantUnchanged':True,'adapterCalls':0,'intent':'PENDING',
                                                'injection':injected,'fanoutRevoked':True,'durableOwnerActive':False,
                                                'regrant':'REFUSED','capabilityReplay':'REFUSED','commandRetried':False}
                            elif case in AUTHORITY_CASES:
                                if gateway.adapter_calls!=0 or sequence[0]!=0 or not injected:
                                    raise ValueError('Native authority fault reached plant adapter')
                                if case=='native-owner-revoked-during-use':
                                    if (injected.get('ownerChecks')!=2 or not injected.get('firstOwnerCheckActive')
                                            or not injected.get('revocationPerformed') or injected.get('durableActiveAfterRevocation') is not False
                                            or grant.durable_active() or not core._revoked):
                                        raise ValueError('Durable revocation did not occur at the declared native owner check')
                                    try:WriterGrant.issue_test_only(inbox,bootstrap.scoped_ingress(scope),lease_ms=1000)
                                    except ValueError:pass
                                    else:raise ValueError('Revoked native command scope regranted')
                                else:
                                    if (injected['elapsedMs']<grant.lease_ms or time.monotonic()>=gateway._deadline
                                            or time.monotonic()>=grant.expires_monotonic or not grant.durable_active() or core._revoked):
                                        raise ValueError('Native expiry was confounded with command/owner expiry or revocation')
                                try:gateway.execute(gateway.capability())
                                except ValueError:pass
                                else:raise ValueError('Consumed authority-fault capability replay accepted')
                                if gateway.adapter_calls!=0 or plant.export()!=before or ledger.inspect()['state']!='PENDING':
                                    raise ValueError('Authority-fault replay changed plant or intent')
                                outcomes[case]={'result':'REFUSED','plantUnchanged':True,'adapterCalls':0,'intent':'PENDING',
                                                'injection':injected,'commandRetried':False,'capabilityReplay':'REFUSED',
                                                'fanoutRevoked':core._revoked,'durableOwnerActive':grant.durable_active(),
                                                'regrant':'REFUSED' if case=='native-owner-revoked-during-use' else 'NOT_REQUESTED',
                                                'commandDeadlineStillLive':time.monotonic()<gateway._deadline}
                            elif case=='native-worker-loss':
                                if gateway.adapter_calls!=0 or sequence[0]!=0 or not injected or injected['exitCode']==0:
                                    raise ValueError('Native worker loss did not refuse before plant entry')
                                try:gateway.execute(gateway.capability())
                                except ValueError:pass
                                else:raise ValueError('Consumed native-loss capability replay accepted')
                                if gateway.adapter_calls!=0:raise ValueError('Native-loss replay reached adapter')
                                if not core._revoked:raise ValueError('Missing native member did not revoke fanout')
                                outcomes[case]={'fanoutRevoked':True,'result':'REFUSED','plantUnchanged':True,'adapterCalls':0,
                                                'intent':'PENDING','injection':injected,'commandRetried':False,'capabilityReplay':'REFUSED'}
                            else:
                                if gateway.adapter_calls != 1 or sequence[0] != (1 if case=='tampered-signature' else 2): raise ValueError('Sensor negative did not reach its declared boundary')
                                expected = {'signed-late-fault':2,'tampered-signature':0,'replayed-sample':1}[case]
                                if source.inspect()['sequence']!=expected: raise ValueError('Sensor replay evidence mismatch')
                                if relay.snapshot()['position'] != ('OPEN' if case=='signed-late-fault' else 'CLOSED'): raise ValueError('Sensor fault/interlock mismatch')
                                outcomes[case] = {'result':'REFUSED','plantUnchanged':True,'acceptedSensorSequence':expected,'breaker':relay.snapshot()['position']}
                        else:
                            if case not in ('healthy',RECOVERY_CASE) or result['readback']['after']['storedEnergyKWh']!=('3.825000' if initialized else '4.375000') or ledger.inspect()['state']!='ACKNOWLEDGED': raise ValueError('Healthy native sensor step mismatch')
                            after = result['readback']['after']
                            expected_import = 1675000 if initialized else 1000000
                            if (after['power']['rawValue'] != (3000 if initialized else 0)
                                    or after['energy']['rawImported'] != expected_import
                                    or after['energy']['rawExported'] != 100000
                                    or after['stateRevision'] != 'sim.1'):
                                raise ValueError('Independent native command meter oracle mismatch')
                            try: gateway.execute(gateway.capability())
                            except ValueError: pass
                            else: raise ValueError('Native protected command replay accepted')
                            if gateway.adapter_calls!=1 or source.inspect()['sequence']!=2: raise ValueError('Native protected replay added an effect')
                            prior_command=remember(gateway,grant,ledger.inspect())
                            outcomes[case] = {'result':'PASS','commandResult':result,'storedEnergyKWh':result['readback']['after']['storedEnergyKWh'],'adapterCalls':1,'acceptedSensorSequence':2,'intent':'ACKNOWLEDGED','commandReplay':'REFUSED'}
                        if case=='healthy':outcomes[case].update({'writerRevision':prior_command['writerRevision'],'capabilitySHA256':prior_command['commitment']})
                        if case==RECOVERY_CASE:
                            outcomes[case]['recovery']=recovery_receipt(rollback_origin,plant,grant,ledger)
                            outcomes[case]['pendingQuarantine']=probe_pending_quarantine(rollback_origin,plant,ledger)
                            outcomes[case]['acknowledgedRestart']=probe_acknowledged_restart(rollback_origin,plant,ledger)
                        if case==HELD_CASES[-1]:rollback_origin=remember_rollback(plant,ledger,grant,before,case)
                        if core_factory is not None:
                            core.close();core=None;ingress=None
                        reopened = DurableStorageStore(plant.path.parent, plant.run_id)
                        if reopened.export() != plant.export(): raise ValueError('Native controlled journal changed after reopen')
                        outcomes[case].update({'opening':opening,'afterRestart':reopened.observe(),
                                               'journal':reopened.export(),'intentSnapshot':ledger.inspect(),
                                               'protectionResults':adapter.protection_results,
                                               'nativeQualificationUsesSeparateSyntheticMeter':not shared_stream,
                                               'qualification':qualification,'coldNativeDecision':cold,'warmupQualification':warmup,
                                               'sharedSnapshot':None if shared is None else shared.body,
                                               'sharedSnapshotSHA256':None if shared is None else shared.digest})
                finally:
                    if core is not None: core.close()
                shared_accounting=None;recovery_accounting=None
                if shared_stream:
                    healthy=outcomes['healthy']
                    snapshot=SharedPlantSnapshot(json.dumps(healthy['sharedSnapshot'],sort_keys=True,separators=(',',':')))
                    factor=pki.paths('factor')
                    shared_accounting=project_shared_journal(snapshot,healthy['journal'],context(tls,factor,True),client,pin(factor['cert']),cp)
                    if shared_accounting['snapshotSHA256']!=healthy['sharedSnapshotSHA256']:
                        raise ValueError('Shared snapshot commitment changed at accounting')
                    if RECOVERY_CASE in outcomes:
                        recovered=outcomes[RECOVERY_CASE];recovery_snapshot=SharedPlantSnapshot(json.dumps(recovered['sharedSnapshot'],sort_keys=True,separators=(',',':')))
                        recovery_accounting=project_shared_journal(recovery_snapshot,recovered['journal'],context(tls,factor,True),client,pin(factor['cert']),cp,command_id=RECOVERY_COMMAND)
            negatives = {}
            def expect(label, ctx=client, expected=sp, action=None, server_ctx=sensor_server):
                try: sensor_pair(server_ctx, ctx, expected, cp, lambda: {'testOnly':True}, action)
                except (OSError, ValueError): negatives[label]='REFUSED'
                else: raise ValueError('Unsafe sensor transport accepted: '+label)
            expect('wrong-server-pin', expected='0'*64)
            expect('unauthorized-client', ctx=context(tls, other))
            missing = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); tls._apply_profile(missing); missing.load_verify_locations(cafile=collector['ca'])
            expect('missing-client-certificate', ctx=missing)
            old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); old.minimum_version=old.maximum_version=ssl.TLSVersion.TLSv1_2; old.load_verify_locations(cafile=collector['ca']); old.load_cert_chain(collector['cert'],collector['key'])
            def handshake(ctx):
                def action(port):
                    with socket.create_connection(('127.0.0.1',port),timeout=3) as raw:
                        with ctx.wrap_socket(raw,server_hostname='127.0.0.1') as sock: sock.sendall(REQUEST); return sock.recv(1)
                return action
            expect('tls12', action=handshake(old))
            weak = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); tls._apply_profile(weak); weak.set_ciphersuites('TLS_AES_128_GCM_SHA256'); weak.load_verify_locations(cafile=collector['ca']); weak.load_cert_chain(collector['cert'],collector['key'])
            expect('nonprofile-suite', action=handshake(weak))
            def plaintext(port):
                with socket.create_connection(('127.0.0.1',port),timeout=3) as sock: sock.sendall(REQUEST); return sock.recv(1)
            expect('plaintext', action=plaintext)
            pki.revoke('collector'); expect('revoked-client', server_ctx=context(tls,sensor,True))
            if source_manifest != hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest():
                raise ValueError('Source package changed during native protection run')
            return {'sourceManifestSHA256':source_manifest,'machinesCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                    'result':'PASS','kind':'TEST_ONLY_NATIVE_PROTECTION_TLS_PEER','at':datetime.now(timezone.utc).isoformat(),'profileId':profile['profileId'],
                    'nativeMembers':runtime_members,
                    'nativeScope':runtime_scope,
                    'sharedPlantStream':shared_stream,'sharedAccounting':shared_accounting,'recoveryAccounting':recovery_accounting,
                    'initializedStorage':initialized,'speculativeSolveBeforeQualification':initialized,'openingTransportAuthenticated':False,'productionAuthorityApproved':False,
                    'cases':outcomes,'protectionTransports':transports,'negativeTransportProbes':negatives,'nativeBuild':provenance,
                    'controlAction':'DENY','behavioralCasesRun':0,'acceptanceStatus':'NOT_RUN','followerParity':'NOT_RUN',
                    'limitations':['Isolated native members '+','.join(runtime_members)+'; not deployed quorum','Generic signed simulator assertions, not physical truth','Held-interval plant and explicit generic protection limits','Startup CRL checks, not live session revocation']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--test-only',action='store_true',required=True)
    p.add_argument('--initialized-storage',action='store_true')
    p.add_argument('--shared-plant-stream',action='store_true')
    p.add_argument('--output',type=Path)
    for name in ['cpp','ci','localai']: p.add_argument('--'+name+'-root',type=Path,required=True)
    a=p.parse_args(); print(json.dumps(run(a.cpp_root.resolve(),a.ci_root.resolve(),a.localai_root.resolve(),a.initialized_storage,a.output,a.shared_plant_stream),indent=2))
