#!/usr/bin/env python3
"""TEST_ONLY native PE/RE local lease gates; not authenticated follower ingress."""
import json
from run_follower_classifier import parser,run
if __name__=='__main__':
    args=parser().parse_args();result=run(args,profile='validity')
    print(json.dumps({'result':result['result'],'followers':result['followers'],'casesCompared':result['casesCompared']}))
    raise SystemExit(result['result']!='PASS')
