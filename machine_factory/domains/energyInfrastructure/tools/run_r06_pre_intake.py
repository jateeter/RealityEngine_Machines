#!/usr/bin/env python3
"""F02: real owner death while PROVISIONED, before utility consumption."""
import json,sys
from run_r06_first_window import crash_child,inspect_child,load,execute

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,utility_consumed=False)
        else:inspect_child(request,utility_consumed=False)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,utility_consumed=False)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
