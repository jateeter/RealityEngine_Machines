#!/usr/bin/env python3
"""Isolated TEST_ONLY pinned backup quarantine and fresh authority requalification."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from authority_bootstrap import AuthorityBootstrap
from backup_recovery import export_test_only, recover_test_only
from observation_inbox import ObservationInbox, configuration, now
from projection_tls import session
from simulator_evidence import sign
from writer_authority import WriterAuthority
from run_sunspec_peer_probe import ROOT, module, environment, context, pin, pair


def scope(store):
    return {'inboxId':store.inspect()['inboxId'],'configurationSHA256':store.config_digest,
            'certificateSHA256':store.config['serverCertificateSHA256'],'epoch':store.config['simulatorEpoch'],
            'sourcePins':store.config['sourcePins']}


def run(ci_root,localai_root):
    pki = module('backup_pki',ci_root/'scripts/lib/re_pki.py')
    tls = module('backup_tls',localai_root/'services/api/core/lane_tls.py')
    block = bytes.fromhex(json.loads((ROOT/'assets/electrical-meter-reading.json').read_text())['blockHex'])
    profile = json.loads((ci_root/'config/transport-profile.json').read_text())
    refusals = {}
    def refused(label, action):
        try:
            action()
        except (OSError,ValueError):
            refusals[label] = 'REFUSED'
        else:
            raise ValueError(label+' unexpectedly accepted')
    with tempfile.TemporaryDirectory(prefix='energy-backup-recovery-') as td, environment({'RE_PKI_DIR':str(Path(td)/'pki')}):
        root = Path(td)
        pki.init()
        for name,role,ips in [('old-meter','server',['127.0.0.1']),('new-meter','server',['127.0.0.1']),('worker','server',['127.0.0.1']),('collector','client',[])]:
            pki.issue(name,role,[],ips,None)
        old,new,worker,collector = [pki.paths(n) for n in ['old-meter','new-meter','worker','collector']]
        client = context(tls,collector)
        def acquire(store, material):
            observed = now()
            receipt,served,error,server_error = pair(context(tls,material,True),client,pin(material['cert']),pin(collector['cert']),block,lambda port:store.poll(port,client))
            if error or server_error or not served['readServed'] or served['writeApplied']:
                raise ValueError('Backup probe authenticated acquisition failed')
            statement = {'schemaVersion':'1.0.0','kind':'SIGNED_TEST_ONLY_SIMULATOR_SAMPLE','configurationSHA256':store.config_digest,'serverCertificateSHA256':pin(material['cert']),'epoch':store.config['simulatorEpoch'],'sequence':receipt['sequence'],'observedAt':observed,'quality':'GOOD','clockUncertaintyMs':10,'clockAuthority':'SIMULATED_CLOCK','calibrationRevision':'GENERIC_SIMULATED_CALIBRATION_V1','blockSHA256':hashlib.sha256(block).hexdigest()}
            return sign(statement,material['key']),Path(material['cert']).read_text()
        with session(worker,collector,profile):
            original = ObservationInbox.create(root/'old-inbox',configuration(pin(old['cert']),60000,simulator_epoch='backup.old.1'))
            authority = WriterAuthority.create_test_only(root/'old-authority')
            old_bootstrap = root/'old-bootstrap.json'
            old_bootstrap_pin = AuthorityBootstrap.provision_test_only(old_bootstrap,authority)
            old_scope = scope(original)
            enrollment = authority.enroll_test_only(old_scope)
            evidence, certificate = acquire(original,old)
            original.consume_simulated(1,evidence,certificate)
            # Snapshot deliberately predates revocation: no old grant may be imported.
            snapshot = root/'snapshot.json'
            snapshot_pin = export_test_only(snapshot,original,authority)
            authority.revoke(enrollment)
            fresh_config = configuration(pin(new['cert']),60000,simulator_epoch='backup.recovered.2')
            refused('wrong-backup-pin',lambda:recover_test_only(snapshot,'0'*64,root/'bad-pin',fresh_config))
            refused('reused-epoch',lambda:recover_test_only(snapshot,snapshot_pin,root/'bad-epoch',{**fresh_config,'simulatorEpoch':'backup.old.1'}))
            refused('reused-certificate',lambda:recover_test_only(snapshot,snapshot_pin,root/'bad-cert',configuration(pin(old['cert']),60000,simulator_epoch='backup.recovered.2')))
            recovered = recover_test_only(snapshot,snapshot_pin,root/'recovered',fresh_config)
            store, policy = recovered['inbox'],recovered['authority']
            if store.inspect()['acquired'] or store.inspect()['consumed'] or store.inspect()['inboxId'] == old_scope['inboxId'] or policy.authority_id == authority.authority_id:
                raise ValueError('Backup identities or receipts became active')
            refused('old-enrollment-scope',lambda:policy.authorize_scope(old_scope))
            refused('reenroll-retired-certificate',lambda:policy.enroll_test_only(old_scope))
            refused('old-authority-id',lambda:WriterAuthority(policy.path.parent,authority.authority_id))
            refused('old-configuration',lambda:ObservationInbox(store.path.parent,original.config))
            refused('old-receipt-replay',lambda:store.consume_simulated(1,evidence,certificate))
            refused('old-bootstrap-pin',lambda:AuthorityBootstrap(recovered['bootstrapPath'],old_bootstrap_pin,policy.path.parent))
            bootstrap = AuthorityBootstrap(recovered['bootstrapPath'],recovered['bootstrapPin'],policy.path.parent)
            new_scope = scope(store)
            refused('implicit-new-enrollment',lambda:bootstrap.scoped_ingress(new_scope))
            new_enrollment = bootstrap.admin().enroll_test_only(new_scope)
            ingress = bootstrap.scoped_ingress(new_scope)
            if not ingress.is_active(new_enrollment,new_scope):
                raise ValueError('Explicit fresh enrollment failed')
            fresh_evidence,fresh_certificate = acquire(store,new)
            refused('old-signed-evidence',lambda:store.consume_simulated(1,evidence,certificate))
            result = store.consume_simulated(1,fresh_evidence,fresh_certificate)
            if not result['simulatorEvidenceVerified'] or not result['observations']['allDataEligible'] or result['assetTruthQualified'] or result['nativeSourceWritten']:
                raise ValueError('Invalid fresh simulation requalification')
            refused('reuse-recovery-destination',lambda:recover_test_only(snapshot,snapshot_pin,root/'recovered',fresh_config))
            if (root/'recovered/quarantined-backup.json').read_bytes() != snapshot.read_bytes():
                raise ValueError('Quarantined archive changed')
            return {'result':'PASS','kind':'TEST_ONLY_QUARANTINED_BACKUP_RECOVERY','negativeProbes':refusals,'freshInboxAndAuthority':True,'oldGrantsImported':False,'archivePreserved':True,'explicitReenrollmentRequired':True,'freshSignedSimulationVerified':True,'nativeSourceWritten':False,'controlAction':'DENY','behavioralCasesRun':0,'integratedRecoveryAcceptance':'NOT_RUN'}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-only',action='store_true',required=True)
    parser.add_argument('--ci-root',type=Path,required=True)
    parser.add_argument('--localai-root',type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.ci_root.resolve(),args.localai_root.resolve()),indent=2))
