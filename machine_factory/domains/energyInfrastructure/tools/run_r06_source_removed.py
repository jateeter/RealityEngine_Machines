#!/usr/bin/env python3
"""F08: actual owner C++ Source removed before the durable RETIRED transition."""
from copy import deepcopy
import json,sys
from run_r06_action_pending import crash_child
from run_r06_service_ack import validate_checkpoint as validate_service_ack
from run_r06_first_window import execute,inspect_child,load


def validate_checkpoint(value):
    if value.get('kind')!='R06_SOURCE_REMOVED_CRASH_CHECKPOINT' or value.get('phase')!='SOURCE_REMOVED_BEFORE_DURABLE_RETIRED':raise ValueError('F08 removal boundary required')
    if value.get('serviceRetireBodyCalls')!=1 or value.get('retiredTransitionBodyCalls')!=0:raise ValueError('F08 requires removal before retirement persistence')
    source=value['nativeSource'];event=value['removalEvent'];expired=event['expired'];removed=event['retired']
    if (event['event']!='ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED' or source['registered'] is not False or source['source'] is not None
        or removed!=source or expired['registered'] is not True or expired['source']['active'] is not False
        or expired['sourceId']!=source['sourceId'] or event['expiredNativeAttempt']['simulationInvoked'] is not False):raise ValueError('F08 actual Source removal/readback differs')
    attempts=value['afterRemovalAttempts']
    if len(attempts)!=2 or any(r['simulationInvoked'] is not False or r['controlAction']!='DENY' for r in attempts) or attempts[0]['simulationCallbacks']!=attempts[1]['simulationCallbacks'] or attempts[0]['simulationCallbacks']!=event['expiredNativeAttempt']['simulationCallbacks']:
        raise ValueError('F08 removed Source invoked a callback')
    before=deepcopy(value);before.update(kind='R06_SERVICE_ACK_CRASH_CHECKPOINT',phase='SERVICE_ACK_COMMITTED_BEFORE_EXPLICIT_SOURCE_REMOVAL',serviceRetireBodyCalls=0,nativeSource=deepcopy(expired))
    validate_service_ack(before)
    return value


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,source_removed=True)
        else:inspect_child(request,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True,source_removed=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
