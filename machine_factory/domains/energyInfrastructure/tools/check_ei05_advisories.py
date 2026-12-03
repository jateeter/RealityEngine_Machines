#!/usr/bin/env python3
"""Evaluate pinned EI05 version ranges without claiming complete vulnerability clearance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]

def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d+\.\d+\.\d+',value):raise ValueError('Exact stable three-part version required')
    return tuple(map(int,value.split('.')))

def evaluate(review,runtime):
    raw=runtime['host']['linkedOpenSSL'].split()
    if len(raw)<2 or raw[0]!='OpenSSL':raise ValueError('Unknown linked TLS implementation')
    versions={'pythonOpenSSL':raw[1],'nodeOpenSSL':runtime['host']['nodeVersions']['openssl']}
    rows=[]
    for advisory in review['advisories']:
        actual=versions[advisory['component']]
        affected=version(advisory['introduced'])<=version(actual)<version(advisory['fixed'])
        rows.append({'id':advisory['id'],'component':advisory['component'],'version':actual,'affectedVersion':affected,'disposition':advisory['disposition'] if affected else 'OUTSIDE_THIS_REVIEWED_RANGE','exposureAssessment':advisory['exposureAssessment']})
    unresolved=bool(review['announcements']) or any(x['affectedVersion'] for x in rows)
    return {'kind':'EI05_ADVISORY_GATE_NOT_COMPLETE_SECURITY_CLEARANCE','status':'BLOCKED_OPEN_ADVISORIES' if unresolved else 'NO_MATCH_IN_BOUNDED_REVIEW_NOT_CLEARANCE','databaseVintage':review['databaseVintage'],'matches':rows,'announcements':review['announcements'],'independentApproval':review['independentApproval'],'completeDatabaseCoverage':False,'controlAction':'DENY'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--review',type=Path,default=ROOT/'assets/ei05-advisory-review.json');p.add_argument('--runtime',type=Path,default=ROOT/'acceptance/ei05-runtime-provenance.json');a=p.parse_args()
    review=json.loads(a.review.read_text())
    if hashlib.sha256(a.runtime.read_bytes()).hexdigest()!=review['runtimeEvidenceSHA256']:raise ValueError('Runtime evidence changed; review its new versions explicitly')
    out=evaluate(review,json.loads(a.runtime.read_text()));out['reviewSHA256']=hashlib.sha256(a.review.read_bytes()).hexdigest();print(json.dumps(out,indent=2));raise SystemExit(2 if out['status']=='BLOCKED_OPEN_ADVISORIES' else 0)
