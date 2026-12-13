#!/usr/bin/env python3
"""F04: abrupt death after actual intent reservation, before adapter entry."""
import json,sys
from run_r06_action_pending import crash_child
from run_r06_first_window import execute,inspect_child,load

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,intent_pending=True)
        else:inspect_child(request,action_pending=True,intent_pending=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True,intent_pending=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
