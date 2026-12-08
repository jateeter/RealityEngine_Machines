#!/usr/bin/env python3
"""Check condition packet or explicit reviewer submission; never signs or closes it."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_packet(root=ROOT):
    root=Path(root);register=json.loads((root/'acceptance/ac01-condition-register.json').read_text())
    for name,digest in [(register['sourceReviewRecord'],register['sourceReviewRecordSHA256']),(register['reviewerAppointment'],register['reviewerAppointmentSHA256']),(register['testEvidenceIndex'],register['testEvidenceIndexSHA256'])]:
        if sha(root/name)!=digest:raise ValueError('Condition packet input changed: '+name)
    rows=register['conditions']
    if len(rows)!=39 or len({x['id'] for x in rows})!=39:raise ValueError('Expected 39 distinct conditions')
    for row in rows:
        for name,key in [('sourceBrief','sourceBriefSHA256'),('assessmentReport','assessmentReportSHA256')]:
            if sha(root/row[name])!=row[key]:raise ValueError('Condition evidence changed: '+row['id'])
        if row['status']!='OPEN' or row['reviewerDisposition'] is not None or row['conditionClosureIssued'] is not False:
            raise ValueError('Prepared packet cannot manufacture reviewer decisions')
    if register['conditionsClosed']!=0 or register['decisionsRecorded']!=0:raise ValueError('Prepared packet is not a decision receipt')
    return register


def validate_submission(register,submission,register_sha):
    if submission.get('registerSHA256')!=register_sha:raise ValueError('Reviewer must address exact packet hash')
    if submission.get('reviewerIdentity')!='john.teeter@urban.systems':raise ValueError('Explicitly appointed reviewer identity required')
    if submission.get('reviewClass')!='AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT':raise ValueError('Author/owner conflict must remain explicit; no independent claim')
    for key in ['reviewedAt','competenceStatement','independenceOrConflictStatement','explicitReviewerAuthorization']:
        if not isinstance(submission.get(key),str) or not submission[key].strip():raise ValueError('Missing reviewer statement: '+key)
    decisions=submission.get('decisions')
    if not isinstance(decisions,list) or not decisions:raise ValueError('Appointment or empty template is not a decision')
    rows={x['id']:x for x in register['conditions']};seen=set()
    for decision in decisions:
        cid=decision.get('conditionId')
        if cid not in rows or cid in seen:raise ValueError('Unknown or duplicate condition decision')
        seen.add(cid)
        if decision.get('disposition') not in ['ACCEPT_FOR_DECLARED_SCOPE','REVISE_AND_RETEST','REJECT','INSUFFICIENT_EVIDENCE']:
            raise ValueError('Explicit supported disposition required')
        if not isinstance(decision.get('rationale'),str) or not decision['rationale'].strip():raise ValueError('Reviewer rationale required')
        status=decision.get('conditionStatus')
        if status not in ['OPEN','ACKNOWLEDGED_ONGOING','SATISFIED']:raise ValueError('Explicit condition status required')
        if status!='OPEN' and decision['disposition']!='ACCEPT_FOR_DECLARED_SCOPE':raise ValueError('A non-acceptance decision cannot satisfy a condition')
        if status=='SATISFIED':
            # Only this local regression condition has sufficient closure-candidate
            # evidence in the frozen packet. Other claims require a revised packet.
            if cid!='R03-C05':raise ValueError('Frozen packet lacks condition-closure qualification; retain open or acknowledge scope')
            if decision.get('evidenceRef')!=rows[cid].get('localEvidence'):raise ValueError('Hash-bound local evidence reference required')
    return {'result':'VALIDATED_FOR_MEMORIALIZATION_NOT_CERTIFICATE','decisionCount':len(decisions),'conditionStatuses':[{k:x[k] for k in ['conditionId','conditionStatus']} for x in decisions],'reviewerStatementsAuthenticatedByThisTool':False,'reviewClass':'AUTHOR_OWNER_REVIEW_NOT_INDEPENDENT','independentEngineeringReviewSatisfied':False,'parentReviewDecisionsChanged':False,'signedCertificateIssued':False,'completeCaseExecuted':False,'domainAdmission':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--submission',type=Path)
    args=parser.parse_args();register=check_packet()
    if args.submission:
        print(json.dumps(validate_submission(register,json.loads(args.submission.read_text()),sha(ROOT/'acceptance/ac01-condition-register.json')),indent=2))
    else:
        receipt=ROOT/'acceptance/ac01-condition-decisions.json'
        if receipt.exists():
            submitted=json.loads(receipt.read_text())
            validated=validate_submission(register,submitted,sha(ROOT/'acceptance/ac01-condition-register.json'))
            if submitted.get('reviewerAppointmentSHA256')!=register['reviewerAppointmentSHA256']:
                raise ValueError('Decision reviewer appointment differs from packet')
            if any(submitted.get(k) is not False for k in ['parentReviewDecisionsChanged','independentEngineeringReviewSatisfied','signedCertificateIssued','cryptographicSignatureVerified','completeCaseExecuted','caseBaselineUpdated','domainAdmission']):
                raise ValueError('Condition receipt cannot promote parent approval, independence, signing, execution or admission')
            for decision in submitted['decisions']:
                if decision.get('evidenceRef') and sha(ROOT/decision['evidenceRef'])!=decision.get('evidenceSHA256'):
                    raise ValueError('Recorded decision evidence changed')
            closed=sum(x['conditionStatus']=='SATISFIED' for x in submitted['decisions'])
            print(json.dumps({'result':'PASS','conditionCount':len(register['conditions']),'decisionsRecorded':validated['decisionCount'],'conditionsClosed':closed,'conditionsRemainingOpen':len(register['conditions'])-closed,'acknowledgedOngoing':sum(x['conditionStatus']=='ACKNOWLEDGED_ONGOING' for x in submitted['decisions']),'conditionsAwaitingDisposition':len(register['conditions'])-validated['decisionCount'],'reviewClass':validated['reviewClass'],'parentReviewDecisionsChanged':False,'verification':'PACKET_AND_UNSIGNED_RECORDED_DECISION_INTEGRITY_NOT_SIGNATURE'},indent=2))
        else:
            print(json.dumps({'result':'PASS','conditionCount':len(register['conditions']),'decisionsRecorded':0,'conditionsClosed':0,'verification':'PACKET_INTEGRITY_ONLY'},indent=2))
