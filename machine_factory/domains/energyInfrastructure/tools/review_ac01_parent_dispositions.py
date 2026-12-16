#!/usr/bin/env python3
"""Join explicit owner workflow decisions; no reviewer credentials or authority inferred."""
import argparse
import json
from pathlib import Path
from ac01_review_overlay import ROOT, canonical, sha
from build_ac01_parent_packets import INDEX, DIRECTORY, PREFIX, APPLICABILITY, REHEARSAL, source, check as check_packets

RECEIPTS = ['acceptance/ac01-r02-parent-owner-disposition.json',
            'acceptance/ac01-r03-parent-owner-disposition.json',
            'acceptance/ac01-r04-parent-owner-disposition.json',
            'acceptance/ac01-r05-parent-owner-disposition.json',
            'acceptance/ac01-r06-parent-owner-disposition.json',
            'acceptance/ac01-r07-parent-owner-disposition.json',
            'acceptance/ac01-r08-parent-owner-disposition.json']
COMPLETE_RUNNER_SOURCES = ['tools/run_ac01_complete.py','tools/ac01_complete_review.py',
    'tools/ac01_complete_native.py','tools/ac01_complete_execution.py','tools/ac01_complete_validation.py']
EXECUTION_PREPARATION_BASIS = {'completeRunnerImplemented':True,'allTenCriteriaRequired':True,
    'exactExecutionContractRequired':True,'signedExecutionReviewRequired':True,
    'trustedReviewerEnrollmentRequired':True,'independentlyCheckedExpectedObservedJoinsRequired':True,
    'fixturePRE03ApprovalEstablished':False,'qualificationFixtureIsExecutionApproval':False,
    'caseBaselineStatus':'NOT_RUN','caseAcceptanceGranted':False,'independentEngineeringReviewEstablished':False,
    'certificateAndAdmissionSeparate':True,'automaticRetryAllowed':False}
INTEGRATION_BASIS = {'actualUtilityWire':'PROJECT_AC01UTILITY1_MTLS_SIGNED_JSON',
    'deliveryModel':'MCP_A2A_SPECIALIST_AGENT_INTEGRATION','qualifiedOasisOperations':[],
    'nativeSoapWsdlToolchainRequired':False,'specialistSoapWsdlRequiredWhenSelectedPeerNeedsIt':True,
    'bacnetWorkingFsgimSurrogate':True,'normativeMappingEquivalenceQualified':False,
    'oasisWireConformanceQualified':False,'liveSpecialistCertificationQualified':False,
    'historicalAdvisoryIndependentOracle':False,'currentEndpointHealthChecked':False,
    'formalFsgimTextRequiredForCurrentImplementation':False}
LIFECYCLE_BASIS = {'utilityMaxAgeMs':120000,'sourceTTLms':1000,'maxCommandLifetimeMs':1000,
    'clockDomains':['UTILITY_INTAKE_FRESHNESS','SOURCE_TTL','NATIVE_COMMAND_LEASE','SIMULATION_TIME'],
    'requiredJoins':['SIGNED_UTILITY','SOURCE','ACTION','OWNER','PLANT','DURABLE_ACK','COMMITTED_READBACK',
                     'SOURCE_EXPIRY','SOURCE_REMOVAL','SERVICE_RETIREMENT'],
    'completion':'DURABLE_COMMAND_ACK_AND_COMMITTED_PLANT_READBACK',
    'acceptedRecoveryScope':'PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION',
    'automaticRetryAllowed':False,'automaticRegrantAllowed':False,'committedCommandReplayAllowed':False,
    'ackFabricationAllowed':False,'oldAuthorityRestorationAllowed':False,
    'laterStepRecoveryQualified':False,'deployedRecoveryQualified':False}
PROTECTION_NUMERIC_KEYS = ['seriesIsolationAfterTripMs','mechanicalOpenAfterTripMs','discreteCutoffAfterTripMs',
    'totalUnservedEnergyWhAtWindowEnd','criticalUnservedEnergyWhAtWindowEnd','oneStepServiceAccountingBoundJ']
PROTECTION_LIMITS = {'healthySeparateSeriesContact':'ASSUMED_NOT_PHYSICALLY_VERIFIED',
    'islandFrequencyStatus':'UNKNOWN','physicalProtectionPerformanceQualified':False,
    'physicalContactIndependenceQualified':False,'uninterruptedServiceQualified':False,
    'stableIslandQualified':False,'gridFormingQualified':False}
METERING_BASIS = {'boundary':'FACILITY_SIDE_PCC','directions':['IMPORT','EXPORT'],'quantumWh':'0.01',
    'counterQuantization':'CUMULATIVE_FLOOR_WITH_RETAINED_RESIDUE','differences':'SAME_EPOCH_ENDPOINTS',
    'refusal':['DISCONTINUITY','OVERFLOW'],'separateAccounting':['FEEDER_LOSS','CAPACITOR_BALANCE','STORAGE_ENERGY'],
    'physicalMeasurementUncertainty':'NOT_QUALIFIED','electricityCarbonIntensity':'UNCOMPUTED'}
STATUS = 'acceptance/ac01-current-owner-review-status.json'
NO_AUTHORITY = ['historicalReviewRecordsChanged','otherParentDispositionsChanged','conditionClosureIssued',
    'executionAuthorized','completeCaseExecuted','caseBaselineUpdated','caseAccepted',
    'independentReviewCompleted','cryptographicSignatureVerified','signingAuthorityEnrolled',
    'signedCertificateIssued','domainAcceptanceWorkflowProvenByThisDecision','domainAdmission',
    'engineeringCompetenceEstablished']


def read(root, name):
    root = Path(root).resolve(strict=True)
    path = (root/name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size>1048576:
        raise ValueError('Bounded disposition source required')
    raw = path.read_bytes();return json.loads(raw),sha(raw)


def validate(receipt, root=ROOT):
    root = Path(root).resolve(strict=True)
    rid = receipt['reviewId']
    if (receipt['kind']!='AC01_EXPLICIT_OWNER_PARENT_WORKFLOW_PROOF_DISPOSITION_NOT_EXECUTION_AUTHORIZATION'
        or rid not in ['R02','R03','R04','R05','R06','R07','R08'] or receipt['requestPacket']!=DIRECTORY+rid.lower()+'.json'
        or receipt['requestIndex']!=INDEX
        or receipt['disposition']!='ACCEPT_EXACT_NOMINAL_SCOPE_WITH_CONTINUING_CONDITIONS_FOR_WORKFLOW_PROOF'
        or receipt['acceptedScope']!='PINNED_NOMINAL_SOFTWARE_SIMULATION_FOR_DOMAIN_ACCEPTANCE_WORKFLOW_PROOF'
        or receipt['parentDecisionRecorded'] is not True or receipt['parentTechnicalScopeAcceptedForWorkflowProof'] is not True):
        raise ValueError('Exact recorded parent workflow-proof disposition required')
    for key in NO_AUTHORITY:
        if receipt[key] is not False:raise ValueError('Disposition cannot promote '+key)
    if receipt['reviewClass']!='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT' or receipt['relevantExperienceProvided'] is not None:
        raise ValueError('Retain actual author/owner scope and absence of a supplied experience statement')
    for name,field in [(receipt['requestPacket'],'requestPacketSHA256'),(INDEX,'requestIndexSHA256'),
        ('acceptance/ac01-reviewer-appointment.json','reviewerAppointmentSHA256'),
        ('acceptance/ac01-engineering-review.json','originalReviewRecordSHA256'),
        ('acceptance/ac01-condition-decisions.json','originalConditionDecisionsSHA256')]:
        if read(root,name)[1]!=receipt[field]:raise ValueError('Disposition source changed: '+name)
    appointment,_ = read(root,'acceptance/ac01-reviewer-appointment.json')
    if receipt['reviewerIdentity']!=appointment['reviewerIdentity']:raise ValueError('Appointed reviewer differs')
    packet,_ = read(root,receipt['requestPacket'])
    expected = [{k:r[k] for k in ['id','status','conditionText']} for r in packet['conditions']]
    rows = {r['id']:r for r in expected}
    open_condition=rid+('-C05' if rid in ['R04','R05','R06','R07','R08'] else '-C04')
    if receipt['continuingConditionDispositions']!=expected or rows[open_condition]['status']!='OPEN':
        raise ValueError('Continuing conditions or open execution dependency changed')
    if rid=='R02':
        if receipt['responseProfile']!={'responseDelayMs':500,'slewRateWPerSecond':1000,'settlingToleranceW':50,'settlingDeadlineMs':4000,'settlingMeaning':'ENTRY_INTO_BAND_NOT_EXACT_TARGET_ARRIVAL'}:
            raise ValueError('Reviewed response model widened')
        if (receipt['explicitUserResponse']!='Accept exact nominal scope with continuing conditions'
            or receipt['explicitRationaleResponse']!='approved for purposes of proof of entire workflow of domain acceptance'
            or receipt['rationaleSource']!='EXPLICIT_REVIEWER_RESPONSE_VERBATIM'):
            raise ValueError('Exact reviewer responses required; no invented credentials or rationale')
    else:
        if rid=='R03':
            profile,pin = read(root,'assets/ac01-electrical-profile.json')
            if (receipt['electricalProfile']!=profile or packet['sourcePins'][PREFIX+'assets/ac01-electrical-profile.json']!=pin
                or rows['R03-C05']['status']!='SATISFIED'):
                raise ValueError('Pinned electrical model or local-regression satisfaction changed')
        elif rid=='R04':
            if receipt['meteringBasis']!=METERING_BASIS:
                raise ValueError('Pinned metering scope, uncertainty limit or carbon restriction changed')
        elif rid=='R05':
            name='acceptance/ac01-r05-technical-assessment.json'
            assessment,pin=read(root,name)
            if receipt['protectionAssessment']!=name or receipt['protectionAssessmentSHA256']!=pin or packet['sourcePins'][PREFIX+name]!=pin:
                raise ValueError('Pinned protection assessment differs')
            protection_expected={k:assessment[k] for k in PROTECTION_NUMERIC_KEYS}|PROTECTION_LIMITS
            if receipt['protectionBasis']!=protection_expected:
                raise ValueError('Protection timing, finite service or qualification limits changed')
        elif rid=='R06':
            name='assets/ac01-operating-service.json';service,pin=read(root,name)
            if (receipt['serviceProfile']!=service or receipt['serviceProfileSHA256']!=pin
                or packet['sourcePins'][PREFIX+name]!=pin):
                raise ValueError('Pinned operating-service profile differs')
            name='tools/ac01_utility_source.py'
            pin=sha(source(root,PREFIX+name))
            if receipt['utilitySourceSHA256']!=pin or packet['sourcePins'][PREFIX+name]!=pin:
                raise ValueError('Pinned utility intake source differs')
            name='acceptance/ac01-r06-c04-owner-disposition.json';prior_c04,pin=read(root,name)
            if (receipt['recoveryConditionReceipt']!=name or receipt['recoveryConditionReceiptSHA256']!=pin
                or packet['sourcePins'][PREFIX+name]!=pin or prior_c04['conditionSatisfiedForAcceptedScope'] is not True
                or prior_c04['acceptedScope']!='PINNED_AC01_FIRST_WINDOW_LOCAL_SIMULATION'
                or prior_c04['broaderRecoveryQualified'] is not False or prior_c04['automaticRecoveryQualified'] is not False
                or rows['R06-C04']['status']!='SATISFIED_EXACT_PINNED_NOMINAL_SCOPE'):
                raise ValueError('Accepted first-window C04 satisfaction cannot be reopened or widened')
            if receipt['lifecycleBasis']!=LIFECYCLE_BASIS:
                raise ValueError('Clock separation, exact lifecycle joins or recovery restrictions changed')
        elif rid=='R07':
            applicability,pin=read(root,APPLICABILITY);index,_=read(root,INDEX)
            if (receipt['applicabilitySupplement']!=APPLICABILITY or receipt['applicabilitySupplementSHA256']!=pin
                or index['applicability']!=APPLICABILITY or index['applicabilitySHA256']!=pin
                or receipt['applicabilitySelections']!={r['id']:r['selection'] for r in applicability['rows']}):
                raise ValueError('Exact current integration applicability supplement required')
            if receipt['integrationBasis']!=INTEGRATION_BASIS:
                raise ValueError('Integration-first delivery, provisional mappings or qualification limits changed')
            if receipt['responseChannel']!='DIRECT_USER_CHAT_AFTER_REQUESTED_QUESTION_REPOST':
                raise ValueError('Preserve the actual direct-chat response provenance')
        else:
            if (receipt['executionPreparationBasis']!=EXECUTION_PREPARATION_BASIS
                or receipt['responseChannel']!='DIRECT_USER_CHAT'
                or receipt['nextWorkplanStep']!='C05-P03_P05_EXACT_EXECUTION_CONTRACT_PREPARATION'
                or any(rows['R08-C%02d'%n]['status']!='OPEN' for n in [3,4,5])):
                raise ValueError('R08 preparation cannot grant execution, condition closure or acceptance')
            pins={name:sha(source(root,PREFIX+name)) for name in COMPLETE_RUNNER_SOURCES}
            if receipt['completeRunnerSourcePins']!=pins or any(packet['sourcePins'][PREFIX+n]!=p for n,p in pins.items()):
                raise ValueError('Reviewed complete-runner source differs')
            raw=source(root,REHEARSAL);fixture=json.loads(raw)['result']
            if (receipt['fixtureEvidencePath']!=REHEARSAL or receipt['fixtureEvidenceSHA256']!=sha(raw)
                or packet['sourcePins'][REHEARSAL]!=sha(raw) or fixture['qualificationFixture'] is not True
                or fixture['completeCaseExecuted'] is not False or fixture['caseAccepted'] is not False
                or next(r['status'] for r in fixture['validation']['criteria'] if r['id']=='PRE03')!='FIXTURE_REVIEW_ONLY_NOT_APPROVED'):
                raise ValueError('Original fixture evidence cannot become genuine approval')
            prior_status=_build_status(root,RECEIPTS[:-1])
            if (receipt['priorWorkflowReviewStatus']!=prior_status
                or receipt['priorWorkflowReviewStatusSHA256']!=sha(canonical(prior_status))
                or receipt['priorWorkflowReviewStatusFileSHA256']!=sha((json.dumps(prior_status,indent=2)+'\n').encode())
                or prior_status['ownerWorkflowDecisionsRecorded']!=6 or prior_status['pendingWorkflowProofReviews']!=['R08']):
                raise ValueError('Exact preceding six scoped owner decisions required')
        if (receipt['explicitUserResponse']!='Accept nominal workflow-proof scope with continuing conditions'
            or receipt['explicitRationaleResponse'] is not None or receipt['rationaleQuestion'] is not None
            or receipt['rationaleSource']!='EXPLICIT_ACCEPTANCE_OF_PRESENTED_WORKFLOW_PROOF_SCOPE'):
            raise ValueError('Do not manufacture a separate rationale or experience statement')
        if receipt['purposeContextReceipt']!=RECEIPTS[0] or receipt['purposeContextUse']!='PRIOR_EXPLICIT_PURPOSE_NOT_NEW_'+rid+'_STATEMENT':
            raise ValueError('Prior purpose must be explicitly attributed')
        prior,pin = read(root,RECEIPTS[0])
        if pin!=receipt['purposeContextReceiptSHA256'] or prior['reviewerIdentity']!=receipt['reviewerIdentity']:
            raise ValueError('Prior purpose receipt or reviewer differs')
        validate(prior,root)
    if receipt['nextReviewId']!={'R02':'R03','R03':'R04','R04':'R05','R05':'R06','R06':'R07','R07':'R08','R08':None}[rid]:raise ValueError('Next pending parent changed')
    return {'result':'VALIDATED_SCOPED_OWNER_RESPONSE_NOT_EXECUTION_AUTHORIZATION','reviewId':rid,
            'reviewerStatementsAuthenticatedByTool':False,'executionAuthorized':False,'domainAdmission':False}


def build(root=ROOT):
    root = Path(root);check_packets(root)
    return _build_status(root,RECEIPTS)


def _build_status(root,receipt_names):
    request,index_sha = read(root,INDEX);original,original_sha = read(root,'acceptance/ac01-engineering-review.json')
    decisions = {};pins = {INDEX:index_sha,'acceptance/ac01-engineering-review.json':original_sha}
    for name in receipt_names:
        receipt,pin = read(root,name);validate(receipt,root)
        if receipt['reviewId'] in decisions:raise ValueError('Duplicate parent disposition')
        decisions[receipt['reviewId']] = {'disposition':receipt['disposition'],'receipt':name,'sha256':pin}
        pins[name] = pin
    rows = [{'id':r['id'],'workflowProofDisposition':decisions.get(r['id'],{}).get('disposition','PENDING'),
             'historicalEngineeringDisposition':next(d['disposition'] for d in original['decisions'] if d['id']==r['id']),
             'decisionEvidence':decisions.get(r['id'])} for r in request['parentReviews']]
    return {'kind':'AC01_CURRENT_OWNER_WORKFLOW_REVIEW_STATUS_NOT_EXECUTION_AUTHORIZATION',
            'rows':rows,'ownerWorkflowDecisionsRecorded':len(decisions),
            'pendingWorkflowProofReviews':[r['id'] for r in rows if r['workflowProofDisposition']=='PENDING'],
            'historicalEngineeringReviewsPending':[r['id'] for r in rows if r['historicalEngineeringDisposition']=='PENDING'],
            'sourcePins':pins,'engineeringCompetenceEstablished':False,'independentReviewCompleted':False,
            'executionAuthorized':False,'completeCaseExecuted':False,'caseAccepted':False,
            'signedCertificateIssued':False,'domainAdmission':False}


def check(root=ROOT):
    expected = build(root)
    if read(root,STATUS)[0]!=expected:raise ValueError('Current owner-review status differs from exact receipts')
    return {'result':'PASS','ownerWorkflowDecisionsRecorded':expected['ownerWorkflowDecisionsRecorded'],
            'pendingWorkflowProofReviews':len(expected['pendingWorkflowProofReviews']),
            'engineeringCompetenceEstablished':False,'executionAuthorized':False,'domainAdmission':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write-status',action='store_true');args=parser.parse_args()
    if args.write_status:(ROOT/STATUS).write_text(json.dumps(build(),indent=2)+'\n')
    print(json.dumps(check()))
