#!/usr/bin/env python3
"""Audit retained R06 lifecycle evidence; never restore permissions or mutate stores."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT_SHA='f82cf04816dfbba7d41153dcdb5b946b247b7566b49b5b5b13546e214b5edc53'
EVENTS=['NATIVE_SOURCE_PROVISIONED','GOVERNED_ACTION_PENDING','ACTUAL_ACTION_ACKNOWLEDGED','ACTUAL_NATIVE_SOURCE_EXPIRED_AND_REMOVED']


def audit_record(record,profile):
    if record['stage']!='RETIRED' or [e['event'] for e in record['events']]!=EVENTS:
        raise ValueError('Incomplete or reordered service lifecycle')
    provision,pending,ack,retirement=record['events']
    identity=profile['nativeSourcePrefix']+record['scope'][:12]
    for state,active in [(provision['readback'],False),(pending['source'],True),(retirement['expired'],False)]:
        if (state['registered'] is not True or state['sourceId']!=identity or state['source']['id']!=identity
                or state['source']['active'] is not active or state['source']['ttlMs']!=profile['sourceTTLms']
                or state['source']['region']!=profile['inputRegion'] or state['controlAction']!='DENY'
                or state['acceptedDomainSourceActivationPerformed'] is not False):
            raise ValueError('Source identity, scope, activation or TTL evidence differs')
    if (pending['actionId']!=profile['actionId'] or ack['intent']['state']!='ACKNOWLEDGED'
            or retirement['expiredNativeAttempt']['simulationInvoked'] is not False
            or retirement['retired']['registered'] is not False
            or retirement['retired']['sourceId']!=identity):
        raise ValueError('ACK, expiry refusal or retirement evidence missing')
    return {'sourceId':identity,'eventsChecked':4,'stage':'RETIRED','expiredAttemptRefused':True,'acceptedDomainActivation':False}


def assess(evidence,root=ROOT):
    root=Path(root);request=json.loads((root/'acceptance/ac01-engineering-review.json').read_text())
    for pin in request['sourcePins']:
        if hashlib.sha256((root/pin['path']).read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('Review source changed: '+pin['path'])
    raw=Path(evidence).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=REPORT_SHA:raise ValueError('Retained execution report hash differs')
    report=json.loads(raw);profile=json.loads((root/'assets/ac01-operating-service.json').read_text())
    rows=[audit_record(x,profile) for x in report['operatingService']]
    if len(rows)!=5 or len({x['sourceId'] for x in rows})!=5:raise ValueError('Five distinct lifecycle scopes required')
    if report['completeCaseExecuted'] is not False:raise ValueError('Unexpected complete-case claim')
    additional=['assets/ac01-operating-service.json','tools/operating_service.py','tools/ac01_utility_source.py','tools/utility_tls_peer.py','tools/command_intent_store.py','tools/process_reconciliation.py','tools/run_ac01_dispatch.py']
    return {'kind':'AC01_R06_RETAINED_LIFECYCLE_AUDIT_NOT_APPROVAL','worksheetSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputSourcePinsSHA256':hashlib.sha256(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'additionalSourceHashes':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in additional},'retainedEvidenceSHA256':REPORT_SHA,'evidenceClass':'HASH_PINNED_HISTORICAL_PARTIAL_NATIVE_RUN_NOT_FRESH_EXECUTION','lifecycleRows':rows,'checksPass':True,'nativeSourceTTLms':profile['sourceTTLms'],'maxNativeCommandLifetimeMs':profile['maxCommandLifetimeMs'],'utilityIntakeMaxAgeMs':120000,'logicalDispatchIntervalMs':900000,'atomicAcrossStores':False,'automaticRetryPermitted':False,'automaticServiceRecoveryQualified':False,'liveTlsHandshakeExecutedByThisAudit':False,'limitations':['Audits reported lifecycle facts, not a fresh native run or independent regeneration of all command/receipt signatures.','Source TTL, native command lease, utility request freshness and simulation time are different clocks.','Generic process reconciliation evidence does not establish operating-service crash-window recovery.','Private host rollback, physical continuity and accepted-domain activation remain outside this evidence.'],'formalDisposition':'PENDING_INDEPENDENT_REVIEW','signedCertificateIssued':False,'completeCaseExecuted':False,'controlAction':'DENY','domainAdmission':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--evidence',type=Path,required=True)
    print(json.dumps(assess(parser.parse_args().evidence),indent=2))
