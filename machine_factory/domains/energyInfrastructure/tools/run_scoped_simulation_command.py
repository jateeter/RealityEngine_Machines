#!/usr/bin/env python3
"""Actual signed mTLS observation -> fresh C++ gate -> single TEST_ONLY dispatch."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import tempfile
import time
import sqlite3
from authenticated_observation_ingress import AuthenticatedObservationIngress, WriterGrant
from authority_bootstrap import AuthorityBootstrap
from native_observation_core import NativeObservationCore, build_native_library
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair
from scoped_simulation_command import ScopedSimulationCommand, adapter
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import FencedStorageAdapter, reconcile
from simulator_evidence import sign
from writer_authority import WriterAuthority

def run(cpp, ci, localai):
    pki = module('command_probe_pki', ci/'scripts/lib/re_pki.py')
    tls = module('command_probe_tls', localai/'services/api/core/lane_tls.py')
    normal = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    held = bytearray(normal); held[14:16] = (10000).to_bytes(2, 'big')
    with tempfile.TemporaryDirectory(prefix='TEST_ONLY_energy_command_') as td:
        work = Path(td)
        plant = DurableStorageStore.create(work/'plant', 'synthetic.scoped.dispatch.1')
        plant_adapter = FencedStorageAdapter(plant)
        opening = {'token': plant.state_token(), 'observation': plant.observe()}
        with environment({'RE_PKI_DIR': str(work/'pki'), 'INSTANCE_CLOCK_DIR': str(work/'clocks'), 'INSTANCE_KLINE_DIR': str(work/'klines')}), build_native_library(cpp) as (library, provenance):
            pki.init()
            for name, role in [('meter', 'server'), ('projection', 'server'), ('collector', 'client')]:
                pki.issue(name, role, [], ['127.0.0.1'] if role == 'server' else [], None)
            meter, projection, collector = [pki.paths(n) for n in ['meter', 'projection', 'collector']]
            server, client = context(tls, meter, True), context(tls, collector)
            sp, cp = pin(meter['cert']), pin(collector['cert'])
            profile = json.loads((ci/'config/transport-profile.json').read_text())
            authority = WriterAuthority.create_test_only(work/'authority')
            bootfile = work/'bootstrap.json'
            bootpin = AuthorityBootstrap.provision_test_only(bootfile, authority)
            boot = AuthorityBootstrap(bootfile, bootpin, authority.path.parent)
            with session(projection, collector, profile):
                store = ObservationInbox.create(work/'inbox', configuration(sp, 30000, simulator_epoch='scoped.command.1'))
                transports = []
                scope = WriterGrant.scope_for(store)
                enrollment = boot.admin().enroll_test_only(scope)
                grant = WriterGrant.issue_test_only(store, boot.scoped_ingress(scope), lease_ms=1000)
                core = NativeObservationCore(library, grant)
                try:
                    ingress = AuthenticatedObservationIngress(store, grant, core)
                    fence_contention = []
                    class SerializingAdapter(FencedStorageAdapter):
                        def execute(self, cmd, authorize):
                            checks = [0]
                            def checked():
                                checks[0] += 1
                                if checks[0] == 2:
                                    try: boot.admin().revoke(enrollment)
                                    except sqlite3.OperationalError as error:
                                        if error.sqlite_errorcode not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED): raise
                                        fence_contention.append('REVOCATION_NOT_COMMITTED_BUSY')
                                    else: raise ValueError('Revocation crossed held authority fence')
                                return authorize()
                            return super().execute(cmd, checked)
                    plant_adapter = SerializingAdapter(plant, lambda: grant.authority.execution_fence(grant.enrollment_id, grant.scope()))
                    ledgers = []
                    def command():
                        ledger = CommandIntentStore.create(work/('command-'+str(len(ledgers))), grant.revision())
                        ledgers.append(ledger)
                        return ScopedSimulationCommand(core, grant, opening['token']['expectedStateSHA256'], intent_store=ledger, persistent_adapter=plant_adapter)
                    def deny(gateway, capability):
                        try: gateway.execute(capability)
                        except ValueError: pass
                        else: raise ValueError('Negative command unexpectedly allowed')
                        if gateway.adapter_calls != 0: raise ValueError('Denied command entered adapter')
                    def acquire(block):
                        observed = now()
                        receipt, served, error, se = pair(server, client, sp, cp, block, lambda port: store.poll(port, client))
                        if error or se or not served['readServed'] or served['writeApplied']:
                            raise ValueError('Command acquisition failed')
                        transports.append(served['transport'])
                        statement = {'schemaVersion': '1.0.0', 'kind': 'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE', 'configurationSHA256': store.config_digest, 'serverCertificateSHA256': sp, 'epoch': grant.epoch, 'sequence': receipt['sequence'], 'observedAt': observed, 'quality': 'GOOD', 'clockUncertaintyMs': 10, 'clockAuthority': 'SIMULATED_CLOCK', 'calibrationRevision': 'GENERIC_SIMULATED_CALIBRATION_V1', 'blockSHA256': hashlib.sha256(block).hexdigest()}
                        return ingress.deliver(receipt['sequence'], sign(statement, meter['key']), Path(meter['cert']).read_text())
                    cold = command(); deny(cold, cold.capability())
                    acquire(normal)
                    changed = command(); cap = changed.capability(); cap['command']['storagePowerKw'] = '3'; deny(changed, cap)
                    acquire(normal)  # New signed observation immediately before the bounded plant transaction.
                    gateway = command(); result = gateway.execute(gateway.capability())
                    readback = result['readback']; after = readback['after']
                    if (Decimal(after['storedEnergyKWh']) != Decimal('5') - Decimal('2')*Decimal('.25')/Decimal('.8')
                            or after['power']['rawValue'] != 0 or after['energy']['rawImported'] != 1000000
                            or after['energy']['rawExported'] != 100000 or after['stateRevision'] != 'sim.1'):
                        raise ValueError('Independent single-step oracle mismatch')
                    try: gateway.execute(gateway.capability())
                    except ValueError: pass
                    else: raise ValueError('Capability replay accepted')
                    if gateway.adapter_calls != 1: raise ValueError('Replay caused another adapter call')
                    successful_ledger = ledgers[-1]
                    reopened_ledger = CommandIntentStore(successful_ledger.path.parent, grant.revision())
                    if reopened_ledger.inspect()['state'] != 'ACKNOWLEDGED': raise ValueError('Command acknowledgement lost after reopen')
                    reconstructed = ScopedSimulationCommand(core, grant, opening['token']['expectedStateSHA256'], intent_store=reopened_ledger, persistent_adapter=plant_adapter)
                    deny(reconstructed, reconstructed.capability())
                    acquire(bytes(held)); blocked = command(); deny(blocked, blocked.capability())
                    acquire(normal); time.sleep(1.05)
                    expired = command(); deny(expired, expired.capability())
                    late_plant = DurableStorageStore.create(work/'late-plant', 'synthetic.late.command.1')
                    late_before = late_plant.export()
                    late_intent = CommandIntentStore.create(work/'late-intent', grant.revision())
                    class RevokingAdapter(FencedStorageAdapter):
                        def execute(self, cmd, authorize):
                            checks = [0]
                            def revoke_before_commit():
                                checks[0] += 1
                                if checks[0] == 2: boot.admin().revoke(enrollment)
                                return authorize()
                            return super().execute(cmd, revoke_before_commit)
                    late_adapter = RevokingAdapter(late_plant)
                    late_state = late_plant.state_token()['expectedStateSHA256']
                    acquire(normal)
                    late_gate = ScopedSimulationCommand(core, grant, late_state, intent_store=late_intent, persistent_adapter=late_adapter)
                    try: late_gate.execute(late_gate.capability())
                    except ValueError: pass
                    else: raise ValueError('Late owner revocation committed a plant change')
                    if late_plant.export() != late_before or late_intent.inspect()['state'] != 'PENDING':
                        raise ValueError('Late revocation lost rollback or uncertainty')
                    recovery = reconcile(reopened_ledger, DurableStorageStore(plant.path.parent, plant.run_id))
                    if recovery['result'] != 'MATCHING_SIMULATED_COMPLETION_FOUND': raise ValueError('Durable plant reconciliation failed')
                    if fence_contention != ['REVOCATION_NOT_COMMITTED_BUSY']: raise ValueError('Authority/plant serialization was not observed')
                    revoked = command(); deny(revoked, revoked.capability())
                    return {'result': 'PASS', 'kind': 'TEST_ONLY_NATIVE_SCOPED_DISPATCH_PROBE', 'controlAction': 'DENY', 'acceptanceStatus': 'NOT_RUN', 'behavioralCasesRun': 0,
                            'authorityPlantCommitOrdering': 'AUTHORITY_RESERVED_THROUGH_PLANT_COMMIT', 'revocationDuringCommit': fence_contention,
                            'readOnlyReconciliation': recovery, 'lateOwnerRevocationBeforeCommit': 'ROLLED_BACK_WITH_PENDING_INTENT',
                            'durableIntentAfterReopen': reopened_ledger.inspect(), 'reconstructedGatewayReplay': 'REFUSED_WITH_ZERO_ADAPTER_CALLS',
                            'adapterCalls': 1, 'zeroAdapterCallDenials': ['cold-native', 'changed-setpoint', 'native-hold', 'native-lease-expired', 'durable-owner-revoked'],
                            'replay': 'REFUSED_WITH_NO_ADDITIONAL_CALL', 'commandResult': result, 'nativeBuild': provenance,
                            'observationTransports': transports,
                            'limitations': ['Single C++ core, not deployed quorum/follower qualification', 'Qualification sample and held-interval plant are separate synthetic fixtures', 'Serialized local policy revocation/plant commit, not atomic multi-database update or privileged rollback defense', 'No physical control or engineering-approved protection']}
                finally:
                    core.close()

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--test-only', action='store_true', required=True)
    for name in ['cpp', 'ci', 'localai']:
        p.add_argument('--'+name+'-root', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(run(a.cpp_root.resolve(), a.ci_root.resolve(), a.localai_root.resolve()), indent=2))
