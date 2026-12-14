#!/usr/bin/env python3
"""F03: real owner death after durable ACTION_PENDING, before command reservation."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from ac01_dispatch import ROOT
from ac01_utility_source import UtilityRequestSource
from command_intent_store import CommandIntentStore
from durable_storage import DurableStorageStore
from fenced_storage_adapter import plant_binding
from operating_service import OperatingServiceSession,inspect as service_inspect
from process_reconciliation import journal_sha
from observation_inbox import ObservationInbox,configuration
from run_r06_first_window import CRASH_EXIT,execute,inspect_child,load,write


def validate_checkpoint(value, *, intent_pending=False):
    if value.get('kind')!=('R06_INTENT_PENDING_CRASH_CHECKPOINT' if intent_pending else 'R06_ACTION_PENDING_CRASH_CHECKPOINT'):raise ValueError('F03 checkpoint kind required')
    if value.get('phase')!=('INTENT_PENDING_COMMITTED_BEFORE_ADAPTER_ENTRY' if intent_pending else 'ACTION_PENDING_COMMITTED_BEFORE_INTENT_RESERVATION'):raise ValueError('F03 transaction boundary differs')
    if value.get('intentExists') is not True or value.get('intentState')!=('PENDING' if intent_pending else 'EMPTY') or (not intent_pending and value.get('intentCommand') is not None):
        raise ValueError('F03 requires an existing empty intent store')
    for key in ['intentReserveCalls','commandGateConstructions','plantEventCount']:
        expected=1 if intent_pending and key!='plantEventCount' else 0
        if type(value.get(key)) is not int or value[key]!=expected:raise ValueError('F03 reached command execution: '+key)
    rows=value['service'];utility=value['utility'];receipt=utility['lastReceipt']
    if len(rows)!=1 or rows[0]['stage']!='ACTION_PENDING' or rows[0]['scope']!=value['writerRevision']:
        raise ValueError('F03 service/owner join differs')
    if utility['nextStep']!=1 or not receipt or receipt['step']!=0:raise ValueError('F03 requires consumed first utility step')
    events=rows[0]['events']
    if [e['event'] for e in events]!=['NATIVE_SOURCE_PROVISIONED','GOVERNED_ACTION_PENDING']:raise ValueError('F03 service event order differs')
    event=events[-1];statement=receipt['statement'];source=value['nativeSource']
    if (event['utilityRequestSHA256']!=receipt['requestSHA256'] or event['command']['id']!=statement['commandId']
        or event['command'].get('storagePowerKw')!=statement.get('storagePowerKw')
        or event['command']['expectedStateSHA256']!=value['stateSHA256'] or statement['stateSHA256']!=value['stateSHA256']
        or statement['journalSHA256']!=value['journalSHA256'] or event['plantBindingSHA256']!=statement['plantBindingSHA256']
        or event['source']['sourceId']!=source['sourceId'] or not source['registered'] or source['source']['active'] is not True):
        raise ValueError('F03 utility/service/Source/plant join differs')
    if intent_pending:
        from command_intent_store import digest
        expected={'plantBindingSHA256':event['plantBindingSHA256'],'command':event['command']}
        if (value['intentCommand']!=expected or value['intent']!={'commandSHA256':digest(expected),'state':'PENDING','receiptSHA256':None}
            or value['capabilityCalls']!=1 or value['adapterCalls']!=0):raise ValueError('F04 intent/command/receipt boundary differs')
    return value


def crash_child(request, *, intent_pending=False, plant_committed=False, intent_acknowledged=False, service_acknowledged=False, source_removed=False):
    if source_removed:service_acknowledged=True
    if service_acknowledged:intent_acknowledged=True
    if intent_acknowledged:plant_committed=True
    if plant_committed:intent_pending=True
    import restarted_owner_qualification as runtime
    from scoped_simulation_command import ScopedSimulationCommand
    state={'workers':{},'reserve':0,'gate':0,'capability':0,'serviceAck':0,'retire':0}
    actual_begin=OperatingServiceSession.begin;actual_worker=runtime.worker_type
    actual_reserve=CommandIntentStore.reserve;actual_gate=ScopedSimulationCommand.__init__;actual_capability=ScopedSimulationCommand.capability;actual_ack=CommandIntentStore.acknowledge;actual_complete=OperatingServiceSession.complete;actual_retire=OperatingServiceSession.retire;actual_transition=OperatingServiceSession._transition
    def worker(name,*args,**kwargs):
        value=actual_worker(name,*args,**kwargs);state['workers'][name]=value._process.pid;return value
    def reserve(self,*args,**kwargs):
        state['reserve']+=1;result=actual_reserve(self,*args,**kwargs)
        if intent_pending and not plant_committed:capture(state['service'])
        return result
    def acknowledge(self,command,response):
        if plant_committed:
            state['response']=response
            if intent_acknowledged:
                result=actual_ack(self,command,response)
                if not service_acknowledged:capture(state['service'])
                return result
            capture(state['service'])
        return actual_ack(self,command,response)
    def complete(self,*args,**kwargs):
        state['serviceAck']+=1;result=actual_complete(self,*args,**kwargs)
        if service_acknowledged:
            from run_r06_service_ack import observe_inactive_denial
            state['postAckSource']=observe_inactive_denial(self.core,self.grant)
            if not source_removed:capture(self)
        return result
    def transition(self,previous,next_stage,event):
        if source_removed and previous=='ACKNOWLEDGED' and next_stage=='RETIRED':
            state['removalEvent']=event
            state['afterRemovalAttempts']=[self.core.attempt_simulation(),self.core.attempt_simulation()]
            capture(self)
        return actual_transition(self,previous,next_stage,event)
    def retire(self,*args,**kwargs):
        state['retire']+=1;return actual_retire(self,*args,**kwargs)
    def gate(self,*args,**kwargs):
        state['gate']+=1;result=actual_gate(self,*args,**kwargs);state['commandGate']=self;return result
    def capability(self):
        state['capability']+=1;return actual_capability(self)
    def begin(self,profile):
        actual_begin(self,profile) # real active-Source checks and SQLite ACTION_PENDING commit
        state['service']=self
        if not intent_pending:capture(self)
    def capture(self):
        plant=DurableStorageStore(Path(request['plantDirectory']),request['runId'])
        utility=UtilityRequestSource(request['ac01UtilityDirectory'],request['ac01UtilitySignerSHA256'],plant_binding(plant))
        ledger=CommandIntentStore(Path(request['directory'])/'intent',self.grant.revision())
        if len(state['workers'])!=4:raise ValueError('All reference worker processes required')
        record={'kind':'R06_INTENT_PENDING_CRASH_CHECKPOINT' if intent_pending else 'R06_ACTION_PENDING_CRASH_CHECKPOINT','phase':'INTENT_PENDING_COMMITTED_BEFORE_ADAPTER_ENTRY' if intent_pending else 'ACTION_PENDING_COMMITTED_BEFORE_INTENT_RESERVATION',
          'pid':os.getpid(),'processGroupId':os.getpgrp(),'parentPid':os.getppid(),'workerPids':state['workers'],
          'sourceManifestSHA256':hashlib.sha256((ROOT/'asset-manifest.json').read_bytes()).hexdigest(),
          'sourceCommit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
          'utility':utility.inspect(),'service':service_inspect(Path(request['ac01OperatingServiceDirectory'])),
          'nativeSource':self.core.source_state(),'journalSHA256':journal_sha(plant.export()),
          'stateSHA256':plant.state_token()['expectedStateSHA256'],'plantEventCount':len(plant.export()['events']),
          'intentExists':True,'intentState':'EMPTY' if ledger.inspect() is None else ledger.inspect()['state'],
          'intent':ledger.inspect(),'capabilityCalls':state['capability'],'adapterCalls':state['commandGate'].adapter_calls if intent_pending else 0,'intentCommand':ledger.command(),'intentReserveCalls':state['reserve'],'commandGateConstructions':state['gate'],
          'authorityId':self.grant.authority.authority_id,'enrollmentId':self.grant.enrollment_id,'scope':self.grant.scope(),
          'writerRevision':self.grant.revision(),'inboxDirectory':str(Path(request['directory'])/'inbox'),
          'inboxConfiguration':ObservationInbox(Path(request['directory'])/'inbox',configuration(self.grant.certificate_sha256,30000,simulator_epoch=self.grant.epoch,reading_profile='REF01_COUPLED')).config}
        if plant_committed:
            adapter=state['commandGate']._persistent_adapter
            opening=json.loads(adapter._prepared[1])
            record.update(kind='R06_PLANT_COMMITTED_CRASH_CHECKPOINT',phase='PLANT_COMMITTED_BEFORE_INTENT_ACK_BODY',
              stateSHA256=request['stateSHA256'],journalSHA256=request['journalSHA256'],openingHeadSHA256=opening['headSHA256'],
              preparedOpeningJournalSHA256=journal_sha(opening),plantJournal=plant.export(),plantObservation=plant.observe(),
              committedJournalSHA256=journal_sha(plant.export()),committedStateSHA256=plant.state_token()['expectedStateSHA256'],
              adapterResponse=state['response'],transactionAudit=adapter.transaction_audit,intentAckBodyCalls=0)
            from run_r06_plant_committed import validate_checkpoint as validate_committed
            if intent_acknowledged:
                from run_r06_intent_ack import validate_checkpoint as validate_ack,read_ack_receipt
                record.update(kind='R06_INTENT_ACK_CRASH_CHECKPOINT',phase='INTENT_ACK_COMMITTED_BEFORE_SERVICE_ACK',intentAckBodyCalls=1,serviceAckBodyCalls=state['serviceAck'],intentReceipt=read_ack_receipt(ledger))
                if service_acknowledged:
                    from run_r06_service_ack import validate_checkpoint as validate_service_ack
                    record.update(kind='R06_SERVICE_ACK_CRASH_CHECKPOINT',phase='SERVICE_ACK_COMMITTED_BEFORE_EXPLICIT_SOURCE_REMOVAL',serviceRetireBodyCalls=state['retire'],postServiceAckSource=state['postAckSource'])
                    if source_removed:
                        from run_r06_source_removed import validate_checkpoint as validate_removed
                        record.update(kind='R06_SOURCE_REMOVED_CRASH_CHECKPOINT',phase='SOURCE_REMOVED_BEFORE_DURABLE_RETIRED',retiredTransitionBodyCalls=0,removalEvent=state['removalEvent'],afterRemovalAttempts=state['afterRemovalAttempts'])
                        validate_removed(record)
                    else:validate_service_ack(record)
                else:validate_ack(record)
            else:validate_committed(record)
        else:validate_checkpoint(record,intent_pending=intent_pending)
        write(Path(request['checkpoint']),record)
        os._exit(CRASH_EXIT) # do not acknowledge, retire, reserve or execute
    runtime.worker_type=worker;OperatingServiceSession.begin=begin
    CommandIntentStore.reserve=reserve;ScopedSimulationCommand.__init__=gate;ScopedSimulationCommand.capability=capability;CommandIntentStore.acknowledge=acknowledge;OperatingServiceSession.complete=complete;OperatingServiceSession.retire=retire;OperatingServiceSession._transition=transition
    runtime.owner(request)
    raise ValueError('F03 fault boundary was not reached')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--crash-child','--inspect-child'):
        request=load(sys.argv[2])
        if sys.argv[1]=='--crash-child':crash_child(request)
        else:inspect_child(request,action_pending=True)
    else:
        from run_authenticated_joint import arguments
        p=arguments()
        for name in ['run-partial','dynamic-ramp','electrical-coupling','operating-service']:p.add_argument('--'+name,action='store_true',required=True)
        result=execute(p.parse_args(),driver_path=__file__,action_pending=True)
        print(json.dumps({'result':result['result'],'windowId':result['windowId'],'allWindowsQualified':False}))
        raise SystemExit(2)
