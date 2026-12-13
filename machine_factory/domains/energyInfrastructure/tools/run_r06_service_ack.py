#!/usr/bin/env python3
"""F07: actual service ACK, inactive-source denial, then death before removal."""
from copy import deepcopy
import json,sys,time
from run_r06_action_pending import crash_child
from run_r06_intent_ack import validate_checkpoint as validate_intent_ack
from run_r06_first_window import execute,inspect_child,load


def observe_inactive_denial(core,grant):
    started=time.monotonic_ns();first=core.source_state();deadline=time.monotonic()+1.5
    last=first
    while last['source']['active'] and time.monotonic()<deadline:
        time.sleep(.01);last=core.source_state()
    if not grant.durable_active() or time.monotonic()>=grant.expires_monotonic:raise ValueError('Owner grant expired or revoked during Source observation')
    if not last['registered'] or last['source']['active']:raise ValueError('Registered Source did not become inactive')
    attempts=[core.attempt_simulation(),core.attempt_simulation()]
    value={'firstSource':first,'inactiveSource':last,'startedMonotonicNs':started,'finishedMonotonicNs':time.monotonic_ns(),
      'order':'OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK' if first['source']['active'] else 'INACTIVE_AT_FIRST_POST_SERVICE_ACK_OBSERVATION',
      'attempts':attempts,'ownerGrantStillActive':grant.durable_active() and time.monotonic()<grant.expires_monotonic,
      'explicitSourceRemovalPerformed':False,'dedicatedTTLOnlyQualification':False}
    validate_observation(value);return value


def validate_observation(value):
    first=value['firstSource'];last=value['inactiveSource']
    if (not first['registered'] or not last['registered'] or first['sourceId']!=last['sourceId']
        or type(first['source']['active']) is not bool or last['source']['active'] is not False
        or first['source']['ttlMs']!=1000 or last['source']['ttlMs']!=1000):raise ValueError('F07 requires registered inactive Source without removal')
    order='OBSERVED_ACTIVE_TO_INACTIVE_AFTER_SERVICE_ACK' if first['source']['active'] else 'INACTIVE_AT_FIRST_POST_SERVICE_ACK_OBSERVATION'
    if value['order']!=order or value['finishedMonotonicNs']<value['startedMonotonicNs']:raise ValueError('F07 observed expiry order differs')
    attempts=value['attempts']
    if len(attempts)!=2 or any(r['simulationInvoked'] is not False or r['reason']!='SOURCE_OR_LEASE_INVALID' or r['controlAction']!='DENY' for r in attempts) or attempts[0]['simulationCallbacks']!=attempts[1]['simulationCallbacks']:
        raise ValueError('F07 requires actual inactive native denial without further callbacks')
    if value['ownerGrantStillActive'] is not True or value['explicitSourceRemovalPerformed'] is not False or value['dedicatedTTLOnlyQualification'] is not False:raise ValueError('F07 cannot promote expiry observation to removal or TTL isolation')
    return value


def validate_checkpoint(value):
    if value.get('kind')!='R06_SERVICE_ACK_CRASH_CHECKPOINT' or value.get('phase')!='SERVICE_ACK_COMMITTED_BEFORE_EXPLICIT_SOURCE_REMOVAL':raise ValueError('F07 service-ACK boundary required')
    if value.get('serviceAckBodyCalls')!=1 or value.get('serviceRetireBodyCalls')!=0 or value.get('capabilityCalls')!=2 or not value['nativeSource']['registered']:raise ValueError('F07 requires service ACK before retirement')
    rows=value['service']
    if len(rows)!=1 or rows[0]['stage']!='ACKNOWLEDGED' or len(rows[0]['events'])!=3:raise ValueError('F07 acknowledged service required')
    event=rows[0]['events'][-1]
    if event['event']!='ACTUAL_ACTION_ACKNOWLEDGED' or event['intent']!=value['intent'] or event['journalHeadSHA256']!=value['plantJournal']['headSHA256'] or event['observation']!=value['plantObservation']:raise ValueError('F07 service/intent/plant ACK join differs')
    validate_observation(value['postServiceAckSource'])
    if value['postServiceAckSource']['inactiveSource']['sourceId']!=value['nativeSource']['sourceId']:raise ValueError('F07 Source identity changed')
    before=deepcopy(value);before.update(kind='R06_INTENT_ACK_CRASH_CHECKPOINT',phase='INTENT_ACK_COMMITTED_BEFORE_SERVICE_ACK',serviceAckBodyCalls=0,capabilityCalls=1)
    before['service'][0].update(stage='ACTION_PENDING',events=before['service'][0]['events'][:2])
    validate_intent_ack(before)
    return value


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request,service_acknowledged=True)
        else:inspect_child(request,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True,intent_pending=True,plant_committed=True,intent_acknowledged=True,service_acknowledged=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
