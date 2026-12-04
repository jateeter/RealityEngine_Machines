"""Trusted TEST_ONLY known-rollback recovery; never resume ambiguous PENDING work."""
import json
from pathlib import Path
from durable_storage import DurableStorageStore
from command_intent_store import CommandIntentStore
from authenticated_observation_ingress import WriterGrant
from fenced_storage_adapter import plant_binding
RECOVERY_CASE='fresh-scope-known-rollback-recovery'
RECOVERY_COMMAND='scoped-recovery-charge'

def remember_rollback(plant,ledger,grant,before,case):
    if type(grant) is not WriterGrant or grant.durable_active() or ledger.inspect()['state']!='PENDING' or plant.export()!=before:
        raise ValueError('Proven unchanged plant, PENDING intent and revoked real writer required')
    command=ledger.command()
    if command['plantBindingSHA256']!=plant_binding(plant) or command['command']['id']!='scoped-ramp-charge':
        raise ValueError('Old command/plant binding mismatch')
    return {'plantDirectory':str(plant.path.parent),'runId':plant.run_id,'ledgerDirectory':str(ledger.path.parent),
            'grant':grant,'before':json.loads(json.dumps(before)),'intent':ledger.inspect(),'originCase':case,
            'plantBinding':plant_binding(plant),'oldCommand':command}

def reopen_rollback(prior):
    if not prior:raise ValueError('Explicit known-rollback origin required')
    plant=DurableStorageStore(Path(prior['plantDirectory']),prior['runId'])
    ledger=CommandIntentStore(Path(prior['ledgerDirectory']),prior['grant'].revision())
    if (prior['grant'].durable_active() or ledger.inspect()!=prior['intent'] or ledger.inspect()['state']!='PENDING'
            or ledger.command()!=prior['oldCommand'] or plant.export()!=prior['before'] or plant_binding(plant)!=prior['plantBinding']):
        raise ValueError('Known-rollback origin changed; no recovery')
    return plant

def recovery_receipt(prior,plant,grant,ledger):
    old=CommandIntentStore(Path(prior['ledgerDirectory']),prior['grant'].revision())
    current=ledger.command();journal=plant.export()
    if (prior['grant'].durable_active() or old.inspect()!=prior['intent'] or old.command()!=prior['oldCommand']
            or grant.revision()==prior['grant'].revision() or not grant.durable_active() or ledger.inspect()['state']!='ACKNOWLEDGED'
            or current['command']['id']!=RECOVERY_COMMAND or current['plantBindingSHA256']!=prior['plantBinding']
            or plant_binding(plant)!=prior['plantBinding'] or len(journal['events'])!=1
            or journal['events'][0]['payload']!=current['command']):
        raise ValueError('Recovery reused old scope/intent or lost its new committed command')
    return {'kind':'TEST_ONLY_KNOWN_ROLLBACK_FRESH_SCOPE_RECOVERY','originCase':prior['originCase'],
            'samePlantBinding':prior['plantBinding'],'oldWriterRevision':prior['grant'].revision(),'newWriterRevision':grant.revision(),
            'oldIntent':old.inspect(),'newIntent':ledger.inspect(),'oldCommandId':prior['oldCommand']['command']['id'],
            'newCommandId':current['command']['id'],'oldOwnerActive':False,'newOwnerActive':True,
            'committedEventCount':len(journal['events']),'oldPendingResubmitted':False}

def validate_recovery(report,trace,audits):
    case=report['cases'][RECOVERY_CASE];proof=case['recovery'];origin=report['cases'][proof['originCase']]
    if (origin['result']!='REFUSED' or origin['transactionAudit'][-1]['event']!='ROLLED_BACK' or not origin['plantUnchanged'] or origin['intent']!='PENDING'
            or case['result']!='PASS' or case['intent']!='ACKNOWLEDGED' or case['adapterCalls']!=1
            or proof['oldIntent']!=origin['intentSnapshot'] or proof['newIntent']!=case['intentSnapshot']
            or proof['oldWriterRevision']==proof['newWriterRevision'] or proof['oldOwnerActive'] or not proof['newOwnerActive']
            or proof['newWriterRevision']!=case['qualification']['delivery']['grantRevision']
            or proof['oldWriterRevision']!=origin['qualification']['delivery']['grantRevision']
            or proof['oldCommandId']!='scoped-ramp-charge' or proof['newCommandId']!=RECOVERY_COMMAND
            or proof['committedEventCount']!=1 or proof['oldPendingResubmitted'] is not False
            or case['journal']['runId']!=origin['journal']['runId']):
        raise ValueError('Known rollback recovery evidence is not bound to both writer scopes and the same plant')
    history=audits[RECOVERY_CASE]
    if len(history)!=7 or any(e['result']!='AGREES' or e['followersVote'] is not False for e in history):
        raise ValueError('Recovery requires cold/expiry/fresh qualification and all three command comparisons')
    return {'samePlantFreshScope':True,'newCommandAcknowledged':True,'oldPendingPreserved':True,'followersVote':False}
