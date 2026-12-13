#!/usr/bin/env python3
"""F06: actual intent ACK commit before service ACK; inspection never resumes."""
from contextlib import closing
from copy import deepcopy
import json,sqlite3,sys
from command_intent_store import digest
from run_r06_action_pending import crash_child
from run_r06_plant_committed import validate_checkpoint as validate_committed
from run_r06_first_window import execute,inspect_child,load


def read_ack_receipt(ledger):
    state=ledger.inspect()
    if state is None or state['state']!='ACKNOWLEDGED':raise ValueError('Actual acknowledged intent required')
    with closing(sqlite3.connect(ledger.path.as_uri()+'?mode=ro',uri=True)) as db:
        rows=db.execute('SELECT receipt FROM intent').fetchall()
    if len(rows)!=1:raise ValueError('Exactly one stored ACK receipt required')
    receipt=json.loads(rows[0][0])
    if digest(receipt)!=state['receiptSHA256']:raise ValueError('Stored ACK digest differs')
    return receipt


def validate_checkpoint(value):
    if value.get('kind')!='R06_INTENT_ACK_CRASH_CHECKPOINT' or value.get('phase')!='INTENT_ACK_COMMITTED_BEFORE_SERVICE_ACK':raise ValueError('F06 ACK boundary required')
    if value.get('intentAckBodyCalls')!=1 or value.get('serviceAckBodyCalls')!=0 or value.get('intentState')!='ACKNOWLEDGED':raise ValueError('F06 requires durable intent ACK before service ACK')
    if value.get('intentReceipt')!=value['adapterResponse'] or value['intent']!={'commandSHA256':digest(value['intentCommand']),'state':'ACKNOWLEDGED','receiptSHA256':digest(value['adapterResponse'])}:
        raise ValueError('F06 stored ACK/command/readback differs')
    # Reuse actual completion joins through a validation-only pre-ACK view.
    before=deepcopy(value);before.update(kind='R06_PLANT_COMMITTED_CRASH_CHECKPOINT',phase='PLANT_COMMITTED_BEFORE_INTENT_ACK_BODY',intentAckBodyCalls=0,intentState='PENDING')
    before['intent'].update(state='PENDING',receiptSHA256=None)
    validate_committed(before)
    return value


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,intent_acknowledged=True)
        else:inspect_child(request,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
