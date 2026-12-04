#!/usr/bin/env python3
"""Historical signed frames through native PE composition and native RE classification."""
import json
from pathlib import Path
from run_follower_classifier import parser,run
from run_voter_core_parity import validate_classifier_records,validate_perception_records
from shared_frame_replay import reconstruct


def perception_cases(records):
    validate_classifier_records(records)
    lifecycle={'never-fed','paused','removed','ttl-expired','refreshed'}
    if any(r['id'] in lifecycle for r in records):raise ValueError('Historical frame cannot select a lifecycle operation')
    rows=[{'id':r['id'],'input':r['input'],'bridgeClassifier':True,
           'expected':[1,1,1,0]+r['expected'][:3]+[0]*9} for r in records]
    if any(any(r['expected'][3:]) for r in records):raise ValueError('Reserved classifier outputs must be zero')
    validate_perception_records(rows)
    return rows


if __name__=='__main__':
    p=parser();p.description=__doc__
    for name in ['source-report','source-inbox']:p.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    for name in ['source-report-sha256','source-inbox-sha256']:p.add_argument('--'+name,required=True)
    args=p.parse_args()
    roots=[args.cpp_root,args.lsp_root,args.scala_root,args.rust_root,args.go_root]
    if args.work_dir.exists() or any(args.work_dir.is_relative_to(root) for root in roots):raise ValueError('New private work directory required')
    dataset=reconstruct(args.source_report,args.source_report_sha256,args.source_inbox,args.source_inbox_sha256,
                        args.work_dir.with_name(args.work_dir.name+'-reconstruction'))
    result=run(args,fixtures=perception_cases(dataset['cases']),profile='perception')
    result.update({'kind':'TEST_ONLY_RECONSTRUCTED_SHARED_FRAME_PE_RE_FOLLOWER_COMPARISON','sourceEvidence':dataset,
                   'currentPeerReauthentication':False,'permissionRestored':False,
                   'peFollowerParity':'BOUNDED_FRESH_SENSOR_TO_CLASSIFIER_SLICE'})
    path=args.work_dir/'stream-report.json';path.write_text(json.dumps(result,indent=2)+'\n');path.chmod(0o600)
    print(json.dumps({'result':result['result'],'framesCompared':result['casesCompared'],'followers':result['followers']}))
    raise SystemExit(result['result']!='PASS')
