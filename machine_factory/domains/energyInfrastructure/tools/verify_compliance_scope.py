#!/usr/bin/env python3
"""Enforce owner-selected integration boundaries without granting compliance."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REF='standards-compliance.json'
TARGET='EI_1_0_OS_2014_ALTERNATE_INTEROP_15_1_5_INTEGRATION'
DOCUMENTS=['standards-inventory.json','implementation-inventory.json','rag-source-manifest.json',
           'acceptance/scope.json','acceptance/workplan.json','acceptance/completion-workplan.json',
           'acceptance/transactive-release-workplan.json','assets/cts-integration-profile.json',
           'acceptance/oasis-engineering-review.json','templates/interoperability-profile.json']


def check(root=ROOT):
    root=Path(root);errors=[]
    def require(ok,message):
        if not ok:errors.append(message)
    try:
        policy=json.loads((root/REF).read_text())
        require(policy['authority']=='EXPLICIT_OWNER_DIRECTION' and policy['deliveryModel']=='MCP_A2A_SPECIALIST_AGENT_INTEGRATION','Owner integration delivery boundary changed')
        require(policy['primaryInterfaces']==['MCP','A2A'],'Primary integration interfaces changed')
        require(policy['eiConformance']['selectedTarget']==TARGET and policy['eiConformance']['claim']=='NOT_CLAIMED_PENDING_VERIFIED_SUPPORTED_SCOPE','Conformance target/claim changed without evidence')
        require(all(v is False for v in policy['nonClaims'].values()),'Integration selection cannot grant implementation, qualification or admission')
        cert=policy['certification']
        require(cert['requiredForCompletion'] is True and cert['selectedAssuranceClass']=='INDEPENDENT_ORGANIZATIONAL' and cert['selfCertificationAllowed'] is False,'Independent certification requirement changed')
        availability=policy['specialistAvailability']
        require(availability['existence']=='OWNER_CONFIRMED' and availability['integrationVerification']=='NOT_RUN' and availability['availabilityIsComplianceEvidence'] is False,'Owner availability confused with verified integration')
        require(not availability['agentIdentities'],'Concrete agent identities need independently reviewed binding evidence')
        docs={name:json.loads((root/name).read_text()) for name in DOCUMENTS}
        require(all(d.get('standardsCompliancePolicy')==REF for d in docs.values()),'Missing compliance delivery boundary in active statement')
        require(all(s.get('complianceStatementRef')==REF for s in docs['standards-inventory.json']['standards']),'A standard lacks the integration compliance statement')
        require(all(s.get('deliveryBoundaryRef')==REF for s in docs['assets/cts-integration-profile.json']['conformanceDeclarations']),'A CTS declaration lacks the delivery boundary')
        plan=docs['acceptance/oasis-engineering-review.json']
        require(plan['conformanceTarget']==TARGET and all(s.get('deliveryBoundaryRef')==REF for s in plan['steps']),'An OASIS workstep bypasses owner integration scope')
        require(plan['fullConformance'] is False and plan['domainAdmission'] is False and plan['ownerAcceptance']=='PENDING','Scope selection cannot grant conformance/admission')
    except (OSError,ValueError,KeyError,TypeError) as exc:errors.append(str(exc))
    return errors


if __name__=='__main__':
    errors=check();print(json.dumps({'result':'FAIL' if errors else 'PASS','errors':errors,'verification':'INTEGRATION_SCOPE_INTEGRITY_ONLY'},indent=2));raise SystemExit(bool(errors))
