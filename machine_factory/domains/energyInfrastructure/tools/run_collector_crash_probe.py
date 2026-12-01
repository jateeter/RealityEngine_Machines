#!/usr/bin/env python3
"""Explicit TEST_ONLY SIGKILL at collector SQLite commit boundaries; no production hooks."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from observation_inbox import ObservationInbox, configuration
from projection_tls import session
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair


def child(args):
    # Only the disposable collector process has an instrumented connection.
    config = json.loads(args.config.read_text())
    store = ObservationInbox(args.directory, config)
    original_connect = sqlite3.connect

    class CheckpointConnection(sqlite3.Connection):
        def commit(self):
            if args.checkpoint == 'after':
                super().commit()
            marker = args.ready.with_suffix('.tmp')
            marker.write_text(json.dumps({'operation':args.operation,'checkpoint':args.checkpoint}))
            marker.chmod(0o600)
            marker.replace(args.ready)
            while True:
                time.sleep(1)  # The parent kills only this task-owned process.

    def instrumented(*a, **kw):
        return original_connect(*a, **kw, factory=CheckpointConnection)

    sqlite3.connect = instrumented
    if args.operation == 'consume':
        store.consume(1)
    else:
        tls = module('crash_child_tls',args.localai_root/'services/api/core/lane_tls.py')
        material = json.loads(args.material.read_text())
        store.poll(args.port, context(tls,material))
    raise ValueError('Collector escaped crash checkpoint')


def run(ci_root, localai_root):
    pki = module('crash_pki',ci_root/'scripts/lib/re_pki.py')
    tls = module('crash_tls',localai_root/'services/api/core/lane_tls.py')
    profile = json.loads((ci_root/'config/transport-profile.json').read_text())
    block = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    results = []
    with tempfile.TemporaryDirectory(prefix='energy-collector-crash-') as td, environment({'RE_PKI_DIR':str(Path(td)/'pki')}):
        root = Path(td)
        pki.init()
        for name, role, ips in [('meter','server',['127.0.0.1']),('worker','server',['127.0.0.1']),('collector','client',[])]:
            pki.issue(name,role,[],ips,None)
        meter, worker, collector = [pki.paths(n) for n in ['meter','worker','collector']]
        server, client = context(tls,meter,True), context(tls,collector)
        sp, cp = pin(meter['cert']), pin(collector['cert'])
        material_file = root/'material.json'
        material_file.write_text(json.dumps({k:str(v) if v is not None else None for k,v in collector.items()}))
        material_file.chmod(0o600)
        with session(worker,collector,profile) as projection:
            config = configuration(sp,max_age_ms=60000)
            config_file = root/'config.json'
            config_file.write_text(json.dumps(config)); config_file.chmod(0o600)

            def acquire(store):
                receipt, served, error, server_error = pair(server,client,sp,cp,block,lambda port:store.poll(port,client))
                if error or server_error or not served['readServed'] or served['writeApplied']:
                    raise ValueError('Crash probe authenticated acquisition failed')
                return receipt

            for operation in ['poll','consume']:
                for checkpoint in ['before','after']:
                    directory = root/(operation+'-'+checkpoint)
                    store = ObservationInbox.create(directory,config)
                    pending = acquire(store) if operation == 'consume' else None
                    ready = root/(operation+'-'+checkpoint+'.ready')

                    def crash(port=0):
                        command = [sys.executable,str(Path(__file__).resolve()),'--test-only','--child','--config',str(config_file),'--directory',str(directory),'--ready',str(ready),'--operation',operation,'--checkpoint',checkpoint,'--port',str(port),'--material',str(material_file),'--localai-root',str(localai_root)]
                        process = subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                        try:
                            deadline = time.monotonic()+15
                            while not ready.exists():
                                if process.poll() is not None or time.monotonic() >= deadline:
                                    raise ValueError('Collector failed to reach commit checkpoint')
                                time.sleep(.02)
                            if json.loads(ready.read_text()) != {'operation':operation,'checkpoint':checkpoint}:
                                raise ValueError('Invalid collector checkpoint')
                            process.kill(); process.wait(timeout=5)
                            if process.returncode != -signal.SIGKILL:
                                raise ValueError('Collector did not die by SIGKILL')
                            return {'collectorKilled':True}
                        finally:
                            if process.poll() is None:
                                process.kill(); process.wait(timeout=5)

                    if operation == 'poll':
                        killed, served, error, server_error = pair(server,client,sp,cp,block,crash)
                        if error or server_error or not killed['collectorKilled'] or not served['readServed'] or served['writeApplied']:
                            raise ValueError('Collector crashed before authenticated read completed')
                    else:
                        crash()
                    # A fresh process died; a fresh handle must recover using ordinary code.
                    store = ObservationInbox(directory,config)
                    state = store.inspect()
                    expected_acquired = int(operation == 'consume' or checkpoint == 'after')
                    expected_consumed = int(operation == 'consume' and checkpoint == 'after')
                    if state['acquired'] != expected_acquired or state['consumed'] != expected_consumed:
                        raise ValueError('Crash violated atomic receipt/watermark state')
                    with closing(store.connect()) as connection:
                        if connection.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                            raise ValueError('Recovered database integrity failure')
                    if expected_acquired == 0:
                        pending = acquire(store)
                    if expected_consumed == 0:
                        recovered = store.consume(1)
                        if pending and recovered['receiptSHA256'] != pending['receiptSHA256']:
                            raise ValueError('Recovery changed the pending receipt')
                        if recovered['observations']['allDataEligible'] or recovered['nativeSourceWritten']:
                            raise ValueError('Crash recovery promoted authority')
                    try:
                        ObservationInbox(directory,config).consume(1)
                    except ValueError:
                        pass
                    else:
                        raise ValueError('Replay accepted after collector crash recovery')
                    results.append({'operation':operation,'checkpoint':checkpoint,'signal':'SIGKILL','recoveredAcquired':expected_acquired,'recoveredConsumed':expected_consumed,'sqliteIntegrity':'ok','replayAfterRecovery':'REFUSED'})
            return {'schemaVersion':'1.0.0','kind':'TEST_ONLY_COLLECTOR_CRASH_PROBE','at':datetime.now(timezone.utc).isoformat(),'result':'PASS','cases':results,'projectionTransport':projection['transport'],'sourceQuality':'UNKNOWN','nativeSourceWritten':False,'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    parser.add_argument('--ci-root',type=Path)
    parser.add_argument('--localai-root',type=Path,required=True)
    parser.add_argument('--child',action='store_true',help=argparse.SUPPRESS)
    for name in ['config','directory','ready','material']:
        parser.add_argument('--'+name,type=Path,help=argparse.SUPPRESS)
    parser.add_argument('--operation',choices=['poll','consume'],help=argparse.SUPPRESS)
    parser.add_argument('--checkpoint',choices=['before','after'],help=argparse.SUPPRESS)
    parser.add_argument('--port',type=int,help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        child(args)
    else:
        if args.ci_root is None:
            parser.error('--ci-root is required')
        print(json.dumps(run(args.ci_root.resolve(),args.localai_root.resolve()),indent=2))
