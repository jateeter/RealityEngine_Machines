#!/usr/bin/env python3
"""TEST_ONLY native source lifecycle slice; followers have no vote or control authority."""
import json
from run_follower_classifier import parser,run
if __name__=='__main__':
    args=parser().parse_args()
    result=run(args,profile='perception')
    print(json.dumps({'result':result['result'],'followers':result['followers'],'casesCompared':result['casesCompared']}))
    raise SystemExit(result['result']!='PASS')
