#!/usr/bin/env python3
"""TEST_ONLY native real-monotonic lease and delayed owner checks across five runtimes."""
import json
from run_follower_classifier import parser,run
from run_voter_core_parity import cases

def realtime_cases():
    row=next(r for r in cases('validity') if r['id']=='fresh-eligible')
    return [{'id':name,'input':list(row['input']),'held':list(row['held']),'expected':expected+[0]*13}
            for name,expected in [('real-live',[1,1,0]),('real-expired',[1,0,0]),('real-owner-delay',[1,0,0]),('real-fresh-recovery',[1,0,1])]]
if __name__=='__main__':
    result=run(parser().parse_args(),fixtures=cases('validity')+realtime_cases(),profile='validity')
    print(json.dumps({'result':result['result'],'casesCompared':result['casesCompared'],'followers':result['followers']}))
    raise SystemExit(result['result']!='PASS')
