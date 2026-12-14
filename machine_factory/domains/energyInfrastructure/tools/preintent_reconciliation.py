"""TEST_ONLY signed utility/pre-intent assessment; never consume, retry or retire."""
from contextlib import ExitStack
import base64,hashlib,json,os,ssl,tempfile
from pathlib import Path
from ac01_utility_source import statement,FIELDS,MAX_AGE_MS
from command_intent_store import digest
from durable_storage import private_path,evaluate
from operating_service import contract
from operating_reconciliation import _snapshot,_json
from simulator_evidence import encoded,command


def _signed_request(evidence,certificate,pin,binding,state,journal):
    raw=encoded(evidence)
    if len(raw)>16384 or not isinstance(evidence,dict) or set(evidence)!={'statement','signature'}:raise ValueError('Bounded signed utility envelope required')
    evidence=_json(raw.decode(),16384);body=evidence['statement']
    if not isinstance(body,dict) or set(body)!=FIELDS or type(body['issuedAtMs']) is not int or not 0<=body['issuedAtMs']<=2**53-1 or type(body['step']) is not int or body['step']!=0:raise ValueError('First-window utility statement required')
    if body!=statement(binding,state,journal,0,body['issuedAtMs']):raise ValueError('Utility state/journal/scenario/command join differs')
    if not isinstance(certificate,str) or len(certificate)>8192 or certificate.count('-----BEGIN CERTIFICATE-----')!=1:raise ValueError('One bounded utility signer certificate required')
    try:
        actual=hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest();signature=base64.b64decode(evidence['signature'],validate=True)
    except (TypeError,ValueError) as error:raise ValueError('Malformed utility certificate/signature') from error
    if actual!=pin or not 1<=len(signature)<=512:raise ValueError('Utility signer pin/signature differs')
    with tempfile.TemporaryDirectory(prefix='TEST_ONLY_utility_assessment_') as tmp:
        p=Path(tmp);(p/'cert').write_text(certificate)
        command(['verify','-trusted',str(p/'cert'),'-partial_chain',str(p/'cert')])
        (p/'public').write_bytes(command(['x509','-in',str(p/'cert'),'-pubkey','-noout']))
        (p/'body').write_bytes(encoded(body));(p/'signature').write_bytes(signature)
        command(['dgst','-sha384','-verify',str(p/'public'),'-signature',str(p/'signature'),str(p/'body')])
    return evidence,hashlib.sha256(raw).hexdigest()


def _absent(directory_fd):
    try:os.stat('intent',dir_fd=directory_fd,follow_symlinks=False)
    except FileNotFoundError:return
    raise ValueError('Pre-intent assessment requires absent intent path, not an empty or broken store')


def assess_preintent(service_directory,owner_directory,plant_directory,utility_directory,scope,run_id,certificate_pin,certificate,evidence):
    import re
    if any(not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v) for v in [scope,certificate_pin]):raise ValueError('Original writer and utility signer pins required')
    if not isinstance(run_id,str) or not re.fullmatch('[a-zA-Z0-9_.-]{1,80}',run_id):raise ValueError('Original run identity required')
    owner=private_path(owner_directory).parent
    with ExitStack() as stack:
        fd=os.open(owner,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);stack.callback(os.close,fd);_absent(fd)
        _,service=_snapshot(stack,service_directory,['SELECT id,binding,contract FROM service_meta','SELECT scope,contract,stage,events FROM service ORDER BY scope'])
        plant_path,plant=_snapshot(stack,plant_directory,['SELECT id,payload,digest FROM journal'])
        _,utility=_snapshot(stack,utility_directory,['SELECT id,config,next_step,last_evaluated,last_receipt FROM utility'])
        binding=digest({'privateStorePath':str(plant_path.resolve()),'runId':run_id});profile,sha=contract()
        if service[0]!=[(1,binding,sha)] or len(service[1])!=1 or service[1][0][:3]!=(scope,sha,'PROVISIONED'):raise ValueError('First-window PROVISIONED service/plant scope required')
        events=_json(service[1][0][3]);source_id=profile['nativeSourcePrefix']+scope[:12]
        if not isinstance(events,list) or len(events)!=1 or events[0].get('event')!='NATIVE_SOURCE_PROVISIONED':raise ValueError('Pre-action service event required')
        source=events[0]['readback']
        if source['registered'] is not True or source['sourceId']!=source_id or source['source']['active'] is not False:raise ValueError('Historical inactive original Source required')
        if len(plant[0])!=1 or plant[0][0][0]!=1:raise ValueError('Exactly one existing plant journal required')
        _,text,journal_sha=plant[0][0]
        if hashlib.sha256(text.encode()).hexdigest()!=journal_sha:raise ValueError('Stored plant journal digest differs')
        journal=_json(text);restored=evaluate(run_id,'OBSERVE',journal)
        if restored['journal']!=journal or journal['events']:raise ValueError('Pre-intent first-window requires unchanged event-free plant')
        state=evaluate(run_id,'STATE_TOKEN',journal)['result']['expectedStateSHA256']
        signed,request_sha=_signed_request(evidence,certificate,certificate_pin,binding,state,journal_sha)
        if len(utility[0])!=1:raise ValueError('Exactly one utility replay record required')
        slot,config_text,next_step,evaluated,receipt_text=utility[0][0];body=signed['statement']
        config={'signerSHA256':certificate_pin,'plantBindingSHA256':binding,'scenarioSHA256':body['scenarioSHA256'],'candidateSHA256':body['candidateSHA256']}
        if slot!=1 or config_text!=encoded(config).decode() or type(next_step) is not int or type(evaluated) is not int:raise ValueError('Utility scope/replay record differs')
        if next_step==0:
            if evaluated!=-1 or receipt_text is not None:raise ValueError('Unconsumed utility record is inconsistent')
            classification='PREINTENT_UTILITY_UNCONSUMED_REQUIRES_REVIEW';receipt=None
        elif next_step==1:
            receipt=_json(receipt_text,16384)
            expected={'kind':'CONSUMED_TEST_ONLY_UTILITY_REQUEST','step':0,'requestSHA256':request_sha,'signerSHA256':certificate_pin,'statement':body,'operationallyAuthorized':False}
            if receipt!=expected or not 0<=evaluated<=2**53-1 or not 0<=evaluated-body['issuedAtMs']<=MAX_AGE_MS:raise ValueError('Consumed utility receipt/clock/signature join differs')
            classification='PREINTENT_UTILITY_CONSUMED_REQUIRES_REVIEW'
        else:raise ValueError('Only first-window utility replay state supported')
        _absent(fd)
        if os.stat(owner,follow_symlinks=False).st_ino!=os.fstat(fd).st_ino or os.stat(owner,follow_symlinks=False).st_dev!=os.fstat(fd).st_dev:raise ValueError('Owner directory changed during assessment')
        return {'kind':'TEST_ONLY_PREINTENT_UTILITY_ASSESSMENT','classification':classification,'scope':scope,'serviceStage':'PROVISIONED',
          'intentStorageStatus':'ABSENT_AT_BOTH_OBSERVATIONS_NOT_HISTORICAL_PROOF','utilityNextStep':next_step,'utilityRequestSHA256':request_sha,
          'utilityReceiptSHA256':None if receipt is None else digest(receipt),'utilitySignerSHA256':certificate_pin,
          'signatureStatus':'PINNED_TEST_SIGNER_RECHECKED_NOT_CURRENT_AUTHORITY','currentUtilityFreshness':'NOT_ASSESSED',
          'contractSHA256':sha,'journalSHA256':journal_sha,'journalHeadSHA256':journal['headSHA256'],'capturedEvidenceSHA256':digest({'service':service,'plant':plant,'utility':utility,'signedRequest':signed}),
          'sourceRemovalStatus':'NOT_ASSESSED','authorityStatus':'NOT_ASSESSED','accountableReviewStatus':'PENDING','serviceScopeStillBlocked':True,
          'utilityConsumedByAssessor':False,'commandRetried':False,'ackWritten':False,'serviceRetired':False,'permissionRestored':False,
          'operationalAuthorizationIssued':False,'domainAdmission':False,'fullAcceptanceCasesRun':0,'controlAction':'DENY'}
