#!/usr/bin/env python3
"""Prepare current review requests; never records decisions or execution authority."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from ac01_review_overlay import ROOT, build_overlay, canonical, sha

PREFIX = 'machine_factory/domains/energyInfrastructure/'
DIRECTORY = 'acceptance/ac01-current-parent-reviews/'
INDEX = 'acceptance/ac01-current-parent-review-packet.json'
APPLICABILITY = 'acceptance/ac01-current-applicability.json'
REHEARSAL = 'docs/handoffs/energy-infrastructure/ac01-complete-runner-rehearsal-evidence.json'
FLAGS = {'decisionRecorded': False, 'executionAuthorized': False, 'completeCaseExecuted': False,
         'caseBaselineUpdated': False, 'independentReviewCompleted': False,
         'signedCertificateIssued': False, 'domainAdmission': False}
QUESTIONS = {
 'R02': 'Does the pinned delay/slew/settling model and independent ramp evidence suffice for nominal software execution, retaining C01–C03 and leaving C04 dependent on genuine reviewed execution?',
 'R03': 'Does the balanced RMS/RC model and independent electrical evidence suffice for nominal software execution, retaining C01–C03 and scoped C05 satisfaction while C04 still needs genuine complete-path evidence?',
 'R04': 'Is facility-side directional PCC accounting, retained quantization residue and separate loss/storage accounting adequate for nominal execution, retaining C01–C04 and withholding physical uncertainty and carbon claims?',
 'R05': 'Is the nominal protection/service-loss behavior adequate for software execution, retaining C01–C04, finite support ending at 725 ms, UNKNOWN island frequency and no physical independence or continuity claim?',
 'R06': 'Is the exact utility/Source/action/plant/ACK/readback/retirement workflow adequate for nominal execution, retaining C01–C03 and accepted first-window C04 satisfaction without extending recovery scope or closing C05?',
 'R07': 'Is the selected project-utility/native simulation boundary acceptable for this nominal case, carrying C01–C04 forward and keeping C05 open for applicable wider integration qualification?',
 'R08': 'Is the separate complete runner, adverse validator and portable evidence chain adequate to prepare an exact execution contract, retaining C01–C02 and leaving C03–C05 open for genuine execution and acceptance?'
}
REMAINING = {
 'R02': ['Genuine reviewed response execution; no manufacturer or wall-clock performance qualification.'],
 'R03': ['Genuine reviewed coupled/protection path; physical fidelity, unbalance and switching remain outside scope.'],
 'R04': ['Genuine complete-case meter/counter evidence; physical uncertainty and emissions attribution remain unqualified.'],
 'R05': ['Genuine reviewed trip/service-loss evidence; separate physical protection coordination/independence remains unqualified.'],
 'R06': ['R06-C05: applicable R07/R08 decisions and genuine fresh execution; later-step/deployed recovery remains separate.'],
 'R07': ['R07-C05: selected boundary review and any actually selected peer qualification; no zero-operation EI conformance claim.'],
 'R08': ['R08-C03: implementation exists, genuine reviewed execution remains pending.',
         'R08-C04: carry forward exact condition dispositions; restrict remaining capabilities explicitly.',
         'R08-C05: accountable acceptance precedes a separate baseline receipt; certification/admission stay separate.']
}
SELECTION = {
 'PROJECT_UTILITY': ('REQUIRED_PROJECT_PROTOCOL', 'Bilateral TLS 1.3 and signed AC01UTILITY1 JSON are required; the fixture run observed them without qualifying an EI operation.'),
 'NATIVE_SERVICE': ('REQUIRED_SIMULATED_NATIVE_WORKFLOW', 'Five distinct owners and current five-voter decisions join utility/intent/ACK/readback/expiry/removal; the new evidence is fixture-only.'),
 'OASIS_EI': ('SEPARATE_INTEGRATION_TARGET_NO_OPERATION_SELECTED', 'Zero EI operations are qualified by this runner. A future selected EI operation requires its artifact/error/peer qualification.'),
 'MCP_A2A': ('OPTIONAL_ADVISORY_SEPARATE_FROM_THIS_RUNNER', 'The complete runner uses signed scripted simulation requests, not live model proposals. Historical live A2A advisory evidence is supplemental, not independent authority or numerical truth.'),
 'SOAP_WSDL_XML': ('CONDITIONAL_ON_SELECTED_PEER', 'No SOAP/WSDL peer is selected by this runner. A peer that requires it must use a qualified specialist integration.'),
 'FSGIM_OPC_DI': ('SEMANTIC_CONTEXT_WITH_BACNET_SURROGATE', 'FSGIM remains the umbrella where applicable; BACnet is the owner-selected working surrogate. Preserve OPC UA DI facets; formal FSGIM text is not a current implementation prerequisite or equivalence proof.'),
 'BEDES_BUILDINGSYNC': ('EXPLICIT_ATTRIBUTE_SUBSET_CONTEXT', 'Retain pinned attribute/metric mappings and project PCC direction; do not infer IEEE/IEC operational conformance.'),
 'ISO4217': ('CONTEXT_NO_MONETARY_PAYLOAD_SELECTED', 'Power commands carry no currency. Retain pinned currency identity/history and EI edition compatibility for future monetary payloads.'),
 'ISO3166': ('CONTEXT_NO_COUNTRY_PAYLOAD_SELECTED', 'Retain code class/provenance and coverage limits; a country code cannot substitute for grid location, timezone or emissions policy.'),
 'BACNET_MQTT': ('SEPARATE_DOMAIN_PROVIDER_TARGET', 'This runner uses coupled SunSpec-style simulated readback. BACnet remains the behind-meter domain integration; MQTT TLS/owned simulator/services, LoRa.x.MQTT and wrapper evaluation remain V0.0.4 under Machines #547 / CI #1066.'),
 'CTS_NIST': ('DESIGN_CONTEXT_NO_MARKET_RUNTIME_SELECTED', 'CTS/NIST guidance remains relevant; no live trade, CTS wire or UCEF/HLA reference execution is selected or qualified by this case.')
}


def source(root, name):
    repo = root.parents[2];path = (repo/name).resolve(strict=True)
    if not path.is_relative_to(repo) or not path.is_file() or path.stat().st_size>4194304:
        raise ValueError('Bounded repository source required: '+name)
    return path.read_bytes()


def render(packet):
    lines = ['# '+packet['id']+' — '+packet['topic'], '',
             '**PENDING reviewer decision. This packet supplies no approval or execution authority.**', '',
             packet['reviewQuestion'], '', '## Existing decisions to carry forward', '']
    for row in packet['conditions']:
        lines.append('- '+row['id']+' — '+row['status']+': '+row['conditionText'])
    lines += ['', 'Accepted child constraints and scoped satisfactions are carried forward; the requested decision is the parent technical scope, not duplicate child acceptance.',
              '', '## Current technical basis', '', *['- '+x for x in packet['technicalBasis']],
              '', 'R01 operating-envelope conditions are inherited verbatim in the JSON packet and bound by its overlay hash.',
              '', '## Current evidence and outstanding work', '', packet['evidenceInterpretation'], '']
    lines += ['- '+x for x in packet['remainingWork']]
    lines += ['', '## Reviewer response required', '',
              'Choose accept for exact nominal execution scope with continuing conditions, revise, defer, or reject. Supply rationale, relevant competence and conflicts; identify this packet and source hashes. No response is preselected or recorded.', '',
              'John Teeter is the appointed author/owner reviewer. Authorship/ownership are recorded; engineering credentials and independent review are not established. Historical dispositions remain unchanged.', '',
              'An accepted technical-scope response must subsequently be bound to a newly prepared exact runtime execution contract and operator-enrolled signing policy. This packet, an unsigned chat response or the historical fixture review does not authorize a run.', '',
              'All required hardware remains simulated; generic asset templates are permitted. Certification and domain admission are separate.', '',
              '## Source commitments', '']
    lines += ['- `'+name+'` — `'+pin+'`' for name,pin in sorted(packet['sourcePins'].items())]
    return '\n'.join(lines)+'\n'


def build(root=ROOT):
    root = Path(root).resolve(strict=True);overlay = build_overlay(root)
    read = lambda name: json.loads(source(root, PREFIX+name))
    review = read('acceptance/ac01-engineering-review.json')
    appointment = read('acceptance/ac01-reviewer-appointment.json')
    original = read('acceptance/ac01-r07-supported-profile.json')
    rehearsal = json.loads(source(root, REHEARSAL));result = rehearsal['result']
    criteria = result['validation']['criteria']
    if (rehearsal['kind']!='AC01_COMPLETE_RUNNER_FIXTURE_REHEARSAL_PORTABLE_EVIDENCE'
        or result['executionStatus']!='QUALIFICATION_REHEARSAL_COMPLETE'
        or result['qualificationFixture'] is not True or result['completeCaseExecuted'] is not False
        or any(result[k] is not False for k in ['caseAccepted','caseBaselineUpdated','independentCertification','domainAdmission'])
        or sha(canonical(result['contract']))!=result['contractSHA256']
        or len(criteria)!=10 or [r['id'] for r in criteria]!=result['contract']['criteria']
        or any(r['status']!=('FIXTURE_REVIEW_ONLY_NOT_APPROVED' if r['id']=='PRE03' else 'OBSERVED_PASS_FIXTURE_REHEARSAL') for r in criteria)):
        raise ValueError('Original fixture evidence cannot become an approval')
    if overlay['pendingParentReviews']!=list(QUESTIONS):raise ValueError('Expected pending parent-review inventory changed; reassess packet')
    if {r['id'] for r in original['rows']}!=set(SELECTION):raise ValueError('Applicability coverage changed')
    live = read('agent-candidates/energy-advisory/live-qualification.json')
    if live['certificationComplete'] is not False or live['actuationAuthorized'] is not False:
        raise ValueError('Advisory evidence cannot supply authority or certification')
    ramp = read('assets/ac01-ramp-profile.json');electrical = read('assets/ac01-electrical-profile.json')
    service = read('assets/ac01-operating-service.json');validation = result['validation']
    basis = {
        'R02':[f"{ramp['responseDelayMs']} ms simulated delay, {ramp['slewRateWPerSecond']} W/s slew, {ramp['settlingToleranceW']} W band by {ramp['settlingDeadlineMs']} ms; entry into band is settling, not exact target arrival.",
               f"{ramp['samplePeriodMs']} ms sampling, {ramp['intervalDurationMs']} ms intervals; independent power/energy tolerances {ramp['oraclePowerToleranceW']} W / {ramp['oracleEnergyToleranceKWh']} kWh."],
        'R03':[f"Balanced {electrical['gridPhaseVoltageV']} V phase / {electrical['gridFrequencyHz']} Hz reference, {electrical['lineResistancePerPhaseOhm']} ohm per phase, {electrical['equivalentBusCapacitanceF']} F equivalent capacitance and {electrical['integrationStepMs']} ms integration step.",
               f"Independent tolerances {electrical['oracleVoltageToleranceV']} V / {electrical['oracleEnergyToleranceJ']} J; {validation['independentElectricalChecks']} electrical checks in the fixture rehearsal; shared reduced-model assumptions remain explicit."],
        'R04':['Facility-side directional PCC import/export; cumulative 0.01 Wh floor counters with retained residue, same-epoch differences and explicit discontinuity/overflow refusal.',
               'Feeder loss, capacitor balance and storage energy remain separately disclosed. Numerical/quantization bounds are not a physical instrument uncertainty budget; electricity carbon intensity remains uncomputed.'],
        'R05':[f"Assumed healthy series contact opens in {electrical['seriesProtectionOpenLatencyMs']} ms; mechanical opening in {electrical['openLatencyMs']} ms; neither establishes physical independence or end-to-end trip timing.",
               f"Support ends at {validation['protectionOracle']['discreteCutoffAfterTripMs']} ms; 1-second total/critical unserved energy is {validation['protectionOracle']['totalUnservedEnergyWhAtWindowEnd']} / {validation['protectionOracle']['criticalUnservedEnergyWhAtWindowEnd']} Wh; 1 ms/up-to-3 J service approximation and UNKNOWN island frequency retained."],
        'R06':[f"Source TTL {service['sourceTTLms']} ms and command lifetime {service['maxCommandLifetimeMs']} ms; utility-intake freshness, Source TTL, native lease and simulation clocks remain separate.",
               'Five distinct command owners, five actual durable ACK/readback joins and five Source retirements; no automatic retry/regrant. C04 is satisfied only for accepted pinned first-window recovery.'],
        'R07':['Required runtime wires are project AC01UTILITY1 bilateral TLS/signed JSON and isolated simulated native workflow. There is no selected EI operation or SOAP/WSDL peer.',
               'FSGIM umbrella/BACnet working surrogate, OPC UA DI facets, BEDES/BuildingSync attributes and ISO code provenance remain explicit limited mappings; broader domain integration qualification stays separate.'],
        'R08':['The implemented separate runner binds all ten criteria, exact sources/dependencies/review/policy and a unique work scope; default reviewer enrollment remains empty.',
               'Fixture PRE03 is unapproved. Original case baseline stays NOT_RUN; no independent engineering review, certification, accountable case acceptance or corpus admission is inferred.']
    }
    names = {'acceptance/ac01-engineering-review.json','acceptance/ac01-condition-register.json',
             'acceptance/ac01-condition-decisions.json','acceptance/ac01-reviewer-appointment.json',
             'acceptance/ac01-r07-supported-profile.json','acceptance/ac01-complete-review-policy.json',
             'acceptance/ac01-r01-c02-owner-disposition.json','acceptance/ac01-r06-c04-owner-disposition.json',
             'assets/ac01-dispatch-scenario.json','standards-compliance.json',
             'documents/integrations/bacnet-fsgim-surrogate.md','assets/bacnet-btm-integration.json',
             'agent-candidates/energy-advisory/live-qualification.json',
             'tools/build_ac01_parent_packets.py','tools/ac01_review_overlay.py','tools/run_ac01_complete.py',
             'tools/ac01_complete_review.py','tools/ac01_complete_native.py','tools/ac01_complete_execution.py',
             'tools/ac01_complete_validation.py','tools/restarted_owner_qualification.py'}
    names |= {p['path'] for p in review['sourcePins']}
    for row in original['rows']:names.add(row['source'])
    for row in review['decisions'][1:]:
        names.update(row['sourceRefs']);names.add(row['technicalAssessment']['report']);names.add(row['technicalAssessment']['document'])
        assessment = read(row['technicalAssessment']['report'])
        worksheet = 'tools/review_ac01_'+row['id'].lower()+'.py'
        if sha(source(root,PREFIX+worksheet))!=assessment['worksheetSHA256']:
            raise ValueError('Historical assessment worksheet changed: '+row['id'])
        names.add(worksheet)
        for name,pin in assessment.get('additionalSourceHashes',{}).items():
            if sha(source(root,PREFIX+name))!=pin:
                raise ValueError('Historical assessment supplementary source changed: '+name)
            names.add(name)
    pins = {PREFIX+n:sha(source(root,PREFIX+n)) for n in sorted(names)}
    pins[REHEARSAL] = sha(source(root,REHEARSAL))
    applicability = {'kind':'AC01_CURRENT_APPLICABILITY_SUPPLEMENT_NOT_CONFORMANCE',
        'supersedesHistoricalClaims':False,'historicalProfileSHA256':pins[PREFIX+'acceptance/ac01-r07-supported-profile.json'],
        'deliveryModel':original['deliveryModel'],'selectedExecutionScope':'PINNED_NOMINAL_FIVE_STEP_SIMULATION',
        'scopeSelectionStatus':'PROPOSED_FOR_PARENT_REVIEW','qualifiedOasisOperations':[],
        'nativeSoapWsdlToolchainRequired':False,'formalFsgimTextRequiredForCurrentImplementation':False,
        'historicalAdvisoryEvidence':{'liveResultRecorded':live['allRolesHaveValidatedLiveResult'],
            'observedDate':live['date'],'currentEndpointHealthChecked':False,'requiredByThisRunner':False,
            'independentNumericalOracle':False,'capabilityCertificationEstablished':False},
        'rows':[{'id':r['id'],'historicalStatus':r['status'],'selection':SELECTION[r['id']][0],
                 'currentBoundary':SELECTION[r['id']][1],'historicalLimitation':r['limitation']} for r in original['rows']],
        'sourcePins':pins,**FLAGS}
    files = {APPLICABILITY:json.dumps(applicability,indent=2)+'\n'}
    register = read('acceptance/ac01-condition-register.json');conditions = {r['id']:r for r in register['conditions']}
    packets = []
    for decision in review['decisions'][1:]:
        ident = decision['id'];path = DIRECTORY+ident.lower()+'.json';brief = DIRECTORY+ident.lower()+'.md'
        packet = {'kind':'AC01_PARENT_TECHNICAL_SCOPE_REVIEW_REQUEST_NOT_APPROVAL','id':ident,
            'topic':decision['topic'],'disposition':'PENDING','reviewer':None,'reviewedAt':None,
            'rationale':None,'proposedReviewerIdentity':appointment['reviewerIdentity'],
            'reviewClass':'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','engineeringCompetenceEstablished':False,
            'scope':'PINNED_NOMINAL_FIVE_STEP_SIMULATION','overlaySHA256':overlay['overlaySHA256'],
            'reviewQuestion':QUESTIONS[ident],
            'conditions':[{**deepcopy(r),'conditionText':conditions[r['id']]['conditionText']} for r in overlay['conditions'] if r['id'].startswith(ident+'-')],
            'inheritedR01Conditions':[{**deepcopy(r),'conditionText':conditions[r['id']]['conditionText']} for r in overlay['conditions'] if r['id'].startswith('R01-')],
            'technicalBasis':basis[ident],
            'remainingWork':REMAINING[ident],
            'evidenceInterpretation':'The separate complete runner is implemented. The five-command/five-voter rehearsal observed 1,435 independent electrical and 886 ramp checks, but PRE03 remains fixture-only. Historical assessments and accepted conditions are preserved; neither the rehearsal nor this packet supplies genuine execution approval or case acceptance.',
            'requestedExecutionScopeDisposition':'ACCEPT_FOR_EXACT_EXECUTION_SCOPE_WITH_CONTINUING_CONDITIONS',
            'allowedResponses':['ACCEPT_EXACT_NOMINAL_SCOPE_WITH_CONTINUING_CONDITIONS','REVISE','DEFER','REJECT'],
            'responseReceived':False,'requiredReviewerInputs':['relevant engineering competence and limits','current author/owner conflicts','rationale and exact packet/source hashes'],
            'executionAuthorizationRequiresNewContract':True,'sourcePins':pins,**FLAGS}
        files[path] = json.dumps(packet,indent=2)+'\n';files[brief] = render(packet)
        packets.append({'id':ident,'packet':path,'sha256':sha(files[path].encode()),'brief':brief,'briefSHA256':sha(files[brief].encode()),'disposition':'PENDING'})
    index = {'kind':'AC01_CURRENT_PARENT_REVIEW_PACKET_INDEX_NOT_APPROVAL','step':'C05-P02',
        'preparedLocalDate':'2026-12-15','parentReviews':packets,'parentCount':7,'conditionCount':sum(len(json.loads(files[r['packet']])['conditions']) for r in packets),
        'inheritedR01ConditionCount':5,'overlaySHA256':overlay['overlaySHA256'],'applicability':APPLICABILITY,'applicabilitySHA256':sha(files[APPLICABILITY].encode()),
        'acceptedChildDecisionsRepeated':False,'historicalRecordsRewritten':False,'sourcePins':pins,**FLAGS}
    files[INDEX] = json.dumps(index,indent=2)+'\n'
    return files


def check(root=ROOT):
    root = Path(root)
    for name,expected in build(root).items():
        if not (root/name).exists() or (root/name).read_text()!=expected:
            raise ValueError('Stale/missing current parent-review asset: '+name)
    return {'result':'PASS','parentPackets':7,'applicabilityRows':11,'decisionsRecorded':0,'executionAuthorized':False,'domainAdmission':False}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args = parser.parse_args()
    if args.write:
        for name,raw in build().items():
            path=ROOT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(raw)
    print(json.dumps(check()))
