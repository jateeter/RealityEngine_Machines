#!/usr/bin/env python3
"""Historical signed frames through named native local validity scenarios."""
import json
from pathlib import Path
from run_follower_classifier import parser,run
from run_voter_core_parity import cases,validate_classifier_records,validate_validity_records
from shared_frame_replay import reconstruct
from observation_inbox import ROOT

SCENARIOS=('fresh-eligible','lease-expired','clock-regressed','paused','removed','owner-denied','owner-lost-at-use',
           'restarted','revoked-cannot-reingest','bad-ingress-clears-lease','repeat-live','fresh-after-expiry','source-ttl-expired')


def validity_cases(records):
    validate_classifier_records(records)
    if len(records)*len(SCENARIOS)>256:raise ValueError('Historical validity expansion exceeds fixture bound')
    profile={r['id']:r for r in cases('validity')}
    if any(r['expected']!=[0,0,1]+[0]*13 for r in records):raise ValueError('Historical validity profile requires eligible signed frames')
    rows=[{'id':r['id']+'/'+scenario,'scenario':scenario,'input':list(r['input']),
           'held':list(profile['hold']['input']),'expected':list(profile[scenario]['expected'])}
          for r in records for scenario in SCENARIOS]
    validate_validity_records(rows)
    return rows


if __name__=='__main__':
    p=parser();p.description=__doc__
    for name in ['source-report','source-inbox']:p.add_argument('--'+name,type=lambda s:Path(s).resolve(),required=True)
    for name in ['source-report-sha256','source-inbox-sha256']:p.add_argument('--'+name,required=True)
    args=p.parse_args()
    roots=[ROOT.parents[2],args.cpp_root,args.lsp_root,args.scala_root,args.rust_root,args.go_root]
    if args.work_dir.exists() or any(args.work_dir.is_relative_to(root) for root in roots):raise ValueError('New private work directory outside sources required')
    dataset=reconstruct(args.source_report,args.source_report_sha256,args.source_inbox,args.source_inbox_sha256,
                        args.work_dir.with_name(args.work_dir.name+'-reconstruction'))
    fixtures=validity_cases(dataset['cases']);result=run(args,fixtures=fixtures,profile='validity')
    result.update({'kind':'TEST_ONLY_HISTORICAL_FRAME_LOCAL_VALIDITY_FOLLOWERS','sourceEvidence':dataset,
                   'historicalFramesReconstructed':len(dataset['cases']),'scenariosPerFrame':list(SCENARIOS),
                   'currentPeerReauthentication':False,'permissionRestored':False,'authenticatedFollowerIngress':'NOT_RUN'})
    path=args.work_dir/'stream-report.json';path.write_text(json.dumps(result,indent=2)+'\n');path.chmod(0o600)
    print(json.dumps({'result':result['result'],'historicalFrames':len(dataset['cases']),'casesCompared':result['casesCompared'],'followers':result['followers']}))
    raise SystemExit(result['result']!='PASS')
