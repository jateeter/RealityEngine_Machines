"""Trusted TEST_ONLY known-rollback recovery; never resume ambiguous PENDING work."""
import hashlib,json
from pathlib import Path
from durable_storage import DurableStorageStore,encode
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

def probe_pending_quarantine(prior,plant,new_ledger):
    """Negative reservation probes only; never call gateway, adapter or STEP."""
    old=CommandIntentStore(Path(prior['ledgerDirectory']),prior['grant'].revision())
    old_before,old_command=old.inspect(),old.command();new_before=new_ledger.inspect();journal=plant.export()
    if old_before['state']!='PENDING' or new_before['state']!='ACKNOWLEDGED' or prior['grant'].durable_active():
        raise ValueError('Revoked PENDING origin and acknowledged recovery required')
    changed=json.loads(json.dumps(old_command));changed['command']['id']='replacement-pending-attempt'
    refused=[]
    for label,command in [('same-command',old_command),('replacement-command',changed)]:
        try:old.reserve(command)
        except ValueError as error:
            if str(error)!='Command slot consumed; reconcile before any new scope':raise
            refused.append(label)
        else:raise ValueError('Reopened PENDING slot reused')
    try:CommandIntentStore(Path(prior['ledgerDirectory']),new_ledger.scope)
    except ValueError as error:
        if str(error)!='Command intent owner scope mismatch':raise
        refused.append('new-scope-on-old-ledger')
    else:raise ValueError('Old intent ledger accepted a new writer scope')
    if old.inspect()!=old_before or old.command()!=old_command or new_ledger.inspect()!=new_before or plant.export()!=journal:
        raise ValueError('Quarantine probe changed intent or plant')
    return {'result':'PASS','refused':refused,'oldIntent':old.inspect(),'newIntent':new_ledger.inspect(),
            'plantUnchanged':True,'gatewayCalls':0,'adapterCalls':0,'pendingCommandExecuted':False}


def probe_acknowledged_restart(prior,plant,new_ledger):
    """Component duplicate probe on the already acknowledged NEW command only."""
    reopened=DurableStorageStore(plant.path.parent,plant.run_id)
    fresh=CommandIntentStore(new_ledger.path.parent,new_ledger.scope)
    old=CommandIntentStore(Path(prior['ledgerDirectory']),prior['grant'].revision())
    journal=reopened.export();ack=fresh.inspect();record=fresh.command();pending=old.inspect()
    if ack['state']!='ACKNOWLEDGED' or pending!=prior['intent'] or record['command']['id']!=RECOVERY_COMMAND:
        raise ValueError('Reopened recovery ACK and original PENDING required')
    duplicate=reopened.step(record['command'])
    if duplicate['replayed'] is not True or duplicate['controlAction']!='DENY':
        raise ValueError('Component duplicate did not report idempotent simulation replay')
    conflicting={**record['command'],'storagePowerKw':'2','expectedStateSHA256':reopened.state_token()['expectedStateSHA256']}
    try:reopened.step(conflicting)
    except ValueError:pass
    else:raise ValueError('Conflicting payload reused acknowledged recovery identity')
    try:fresh.acknowledge(record,duplicate)
    except ValueError as error:
        if str(error)!='No matching pending command':raise
    else:raise ValueError('Acknowledged recovery receipt rewritten')
    after=reopened.export()
    if after!=journal or len(after['events'])!=1 or fresh.inspect()!=ack or old.inspect()!=pending or prior['grant'].durable_active():
        raise ValueError('Restart/idempotency probe changed plant, ACK or old quarantine')
    return {'result':'PASS','componentDuplicateReplayed':True,'conflictingPayload':'REFUSED','acknowledgementRewrite':'REFUSED',
            'beforeJournalSHA256':hashlib.sha256(encode(journal).encode()).hexdigest(),
            'afterJournalSHA256':hashlib.sha256(encode(after).encode()).hexdigest(),
            'committedEventCount':len(after['events']),'acknowledgedIntent':ack,'oldPendingIntent':pending,
            'nativeAuthorizationPerformed':False,'pendingCommandExecuted':False,'controlAction':'DENY'}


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
    quarantine=case['pendingQuarantine']
    if (quarantine['result']!='PASS' or quarantine['refused']!=['same-command','replacement-command','new-scope-on-old-ledger']
            or quarantine['oldIntent']!=proof['oldIntent'] or quarantine['newIntent']!=proof['newIntent']
            or not quarantine['plantUnchanged'] or quarantine['gatewayCalls']!=0 or quarantine['adapterCalls']!=0
            or quarantine['pendingCommandExecuted'] is not False):
        raise ValueError('Reopened PENDING quarantine is not preserved')
    restarted=case['acknowledgedRestart'];accounting=report['recoveryAccounting']
    if (restarted['result']!='PASS' or restarted['componentDuplicateReplayed'] is not True
            or restarted['conflictingPayload']!='REFUSED' or restarted['acknowledgementRewrite']!='REFUSED'
            or restarted['beforeJournalSHA256']!=restarted['afterJournalSHA256'] or restarted['committedEventCount']!=1
            or restarted['acknowledgedIntent']!=proof['newIntent'] or restarted['oldPendingIntent']!=proof['oldIntent']
            or restarted['nativeAuthorizationPerformed'] is not False or restarted['pendingCommandExecuted'] is not False
            or accounting['result']!='PASS' or not all(accounting['checks'].values())
            or accounting['allocation']['journalHeadSHA256']!=case['journal']['headSHA256']):
        raise ValueError('Acknowledged recovery restart, idempotency or independent accounting differs')
    history=audits[RECOVERY_CASE]
    if len(history)!=7 or any(e['result']!='AGREES' or e['followersVote'] is not False for e in history):
        raise ValueError('Recovery requires cold/expiry/fresh qualification and all three command comparisons')
    return {'samePlantFreshScope':True,'newCommandAcknowledged':True,'oldPendingPreserved':True,'followersVote':False}
