#!/usr/bin/env python3
"""F05: committed plant completion with intent ACK still absent; never retry."""
from copy import deepcopy
import json,sys
from process_reconciliation import journal_sha
from run_r06_action_pending import crash_child,validate_checkpoint as validate_reserved
from run_r06_first_window import execute,inspect_child,load


def validate_checkpoint(value):
    if value.get('kind')!='R06_PLANT_COMMITTED_CRASH_CHECKPOINT' or value.get('phase')!='PLANT_COMMITTED_BEFORE_INTENT_ACK_BODY':raise ValueError('F05 commit boundary required')
    if value.get('plantEventCount')!=1 or value.get('adapterCalls')!=1 or value.get('intentAckBodyCalls')!=0:raise ValueError('F05 requires one effect before ACK')
    # Reuse the pre-command identity/intent joins, preserving the actual report.
    before=deepcopy(value);before.update(kind='R06_INTENT_PENDING_CRASH_CHECKPOINT',phase='INTENT_PENDING_COMMITTED_BEFORE_ADAPTER_ENTRY',plantEventCount=0,adapterCalls=0)
    before['nativeSource']['source']['active']=value['service'][0]['events'][-1]['source']['source']['active']
    validate_reserved(before,intent_pending=True)
    journal=value['plantJournal'];response=value['adapterResponse'];events=journal['events']
    if len(events)!=1 or value['preparedOpeningJournalSHA256']!=value['journalSHA256'] or journal_sha(journal)!=value['committedJournalSHA256']:
        raise ValueError('F05 committed journal differs')
    event=events[0];command=value['intentCommand']['command'];receipt=response['receipt']
    if (event['operation']!='STEP' or event['payload']!=command or event['previousSHA256']!=value['openingHeadSHA256']
        or journal['headSHA256']!=event['eventSHA256'] or event['receipt']!=receipt
        or response['beforeStateSHA256']!=value['stateSHA256'] or response['after']!=value['plantObservation']
        or receipt['observation']!=response['after'] or receipt['applied'] is not True or receipt['replayed'] is not False
        or receipt['stateBinding']['matched'] is not True or receipt['simulationOnly'] is not True or receipt['controlAction']!='DENY'
        or value['committedStateSHA256']==value['stateSHA256']):raise ValueError('F05 event/intent/receipt/readback join differs')
    audit=value['transactionAudit']
    if ([r['event'] for r in audit]!=['BEGIN','CANDIDATE_UPDATED','COMMITTED'] or audit[0]['beforeJournalSHA256']!=value['journalSHA256']
        or audit[1]['candidateSHA256']!=value['committedJournalSHA256'] or audit[1]['transactionReadbackMatched'] is not True):
        raise ValueError('F05 requires actual committed transaction readback')
    return value


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,plant_committed=True)
        else:inspect_child(request,action_pending=True,intent_pending=True,plant_committed=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True,intent_pending=True,plant_committed=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
