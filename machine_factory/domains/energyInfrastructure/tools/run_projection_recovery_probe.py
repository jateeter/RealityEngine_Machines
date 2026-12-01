#!/usr/bin/env python3
"""Isolated TEST_ONLY worker crash/restart and identity-rotation recovery probe."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from observation_inbox import ObservationInbox, configuration
from projection_tls import session
from run_sunspec_peer_probe import module, environment, context, pin, pair, ROOT


def run(ci_root, localai_root):
    pki = module('energy_recovery_pki', ci_root/'scripts/lib/re_pki.py')
    tls = module('energy_recovery_tls', localai_root/'services/api/core/lane_tls.py')
    profile = json.loads((ci_root/'config/transport-profile.json').read_text())
    block = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    outcomes = {}

    def refused(name, action):
        try:
            action()
        except (OSError, ValueError):
            outcomes[name] = 'REFUSED'
        else:
            raise ValueError(name+' unexpectedly accepted')

    with tempfile.TemporaryDirectory(prefix='energy-projection-recovery-') as td, environment({'RE_PKI_DIR':str(Path(td)/'pki')}):
        pki.init()
        for name, role, ips in [('meter','server',['127.0.0.1']), ('worker','server',['127.0.0.1']), ('rotated-worker','server',['127.0.0.1']), ('collector','client',[])]:
            pki.issue(name, role, [], ips, None)
        meter, worker, rotated, collector = [pki.paths(n) for n in ['meter','worker','rotated-worker','collector']]
        server, client = context(tls, meter, True), context(tls, collector)
        meter_pin, client_pin = pin(meter['cert']), pin(collector['cert'])
        directory = Path(td)/'inbox'

        def acquire(store):
            receipt, served, error, server_error = pair(server, client, meter_pin, client_pin, block, lambda port:store.poll(port,client))
            if error or server_error or not served['readServed'] or served['writeApplied']:
                raise ValueError('Authenticated recovery acquisition failed')
            return receipt

        with session(worker, collector, profile) as active:
            original = configuration(meter_pin, max_age_ms=30000)
            store = ObservationInbox.create(directory, original)
            acquire(store)
            store.consume(1)
            pending = acquire(store)
            before = store.inspect()
            active['process'].kill()
            active['process'].wait(timeout=5)
            refused('worker-loss-consumption', lambda:store.consume(2))
            if store.inspect() != before:
                raise ValueError('Worker loss changed durable watermarks')
        with session(worker, collector, profile) as restarted:
            if configuration(meter_pin,max_age_ms=30000) != original:
                raise ValueError('Same-identity restart changed durable scope')
            store = ObservationInbox(directory, original)
            recovered = store.consume(2)
            if recovered['receiptSHA256'] != pending['receiptSHA256'] or store.inspect()['consumed'] != 2:
                raise ValueError('Restart did not recover the exact pending receipt')
            refused('replay-after-restart', lambda:store.consume(2))
            restart_transport = restarted['transport']
            archived_bytes = store.path.read_bytes()
        pki.revoke('worker')
        with session(rotated, collector, profile) as changed:
            replacement = configuration(meter_pin,max_age_ms=30000)
            if replacement['projectionScope'] == original['projectionScope']:
                raise ValueError('Rotation failed to change scope')
            refused('stale-open-handle', store.inspect)
            refused('stale-configuration-reopen', lambda:ObservationInbox(directory,original))
            # A new identity cannot relabel old receipts by supplying a new configuration.
            refused('rebind-old-inbox', lambda:ObservationInbox(directory,replacement).inspect())
            fresh = ObservationInbox.create(Path(td)/'fresh-inbox',replacement)
            receipt = acquire(fresh)
            result = fresh.consume(1)
            if receipt['inboxId'] == pending['inboxId'] or result['observations']['allDataEligible'] or result['nativeSourceWritten']:
                raise ValueError('Rotation reused identity or promoted observation authority')
            rotated_transport = changed['transport']
        if store.path.read_bytes() != archived_bytes:
            raise ValueError('Rotation mutated the old inbox')
        def retired_identity():
            with session(worker,collector,profile):
                raise AssertionError('Retired server certificate was accepted')
        refused('revoked-worker-restart', retired_identity)
        return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_PROJECTION_RECOVERY_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS',
                'restartTransport':restart_transport,'rotatedTransport':rotated_transport,'negativeProbes':outcomes,
                'sameIdentityPendingReceiptRecovered':True,'watermarksPreservedAfterLoss':True,'oldInboxUnchangedAfterRotation':True,
                'rotatedIdentityRequiresFreshInbox':True,'sourceQuality':'UNKNOWN','nativeSourceWritten':False,
                'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    parser.add_argument('--ci-root',type=Path,required=True)
    parser.add_argument('--localai-root',type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.ci_root.resolve(),args.localai_root.resolve()),indent=2))
