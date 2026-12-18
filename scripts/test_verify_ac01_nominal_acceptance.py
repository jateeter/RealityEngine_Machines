"""Reject widened acceptance, changed evidence and silent baseline application."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

API=runpy.run_path(str(Path(__file__).with_name('verify-ac01-nominal-acceptance.py')))
BASELINE=runpy.run_path(str(Path(__file__).with_name('materialize-ac01-nominal-baseline.py')))


class NominalAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt=json.loads(API['RECEIPT'].read_text());cls.proposal=json.loads(API['PROPOSAL'].read_text())

    def refuse(self,mutate):
        receipt=deepcopy(self.receipt);proposal=deepcopy(self.proposal);mutate(receipt,proposal)
        with self.assertRaises(ValueError):API['verify'](receipt,proposal)

    def test_actual_owner_acceptance_and_unapplied_scoped_proposal(self):
        result=API['verify'](deepcopy(self.receipt),deepcopy(self.proposal))
        self.assertTrue(result['caseAcceptedForNominalWorkflowProof'])
        self.assertTrue(result['proposalIsPreApplicationSnapshot']);self.assertFalse(result['canonicalBaselineChanged'])
        self.assertFalse(result['currentExecutionAuthority']);self.assertFalse(result['domainAdmission'])

    def test_scope_class_and_explicit_response_cannot_be_widened(self):
        for field,value in [('scope','ALL_DOMAIN_ACCEPTANCE'),('reviewClass','INDEPENDENT_ENGINEERING_REVIEW'),
                            ('acceptanceClass','RELEASE_ACCEPTANCE'),('explicitUserResponse','implicit continue')]:
            self.refuse(lambda r,p:r.update({field:value}))

    def test_no_signed_acceptance_certification_or_authority_inferred(self):
        for flag in ('unrestrictedCaseAcceptanceGranted','cryptographicAcceptanceSignatureProvided',
                     'canonicalAcceptanceBaselineChanged','independentEngineeringReviewEstablished',
                     'currentExecutionAuthorityGranted','independentCertification','domainAdmission'):
            self.refuse(lambda r,p:r.update({flag:True}))

    def test_wrong_evidence_or_execution_join_refused_even_with_new_receipt_digest(self):
        def mutate(receipt,proposal):
            receipt['sourcePins']['evidenceSHA256']='0'*64
            proposal['ownerAcceptanceReceiptSHA256']=API['sha'](API['canonical'](receipt))
        self.refuse(mutate)
        self.refuse(lambda r,p:r.update(executionId='different-execution'))
        self.refuse(lambda r,p:r.update(acceptedEvidencePublishedAtCommit='0'*40))

    def test_no_condition_waiver_recovery_widening_or_new_testimony(self):
        self.refuse(lambda r,p:r['continuingConditions']['waivedConditionIds'].append('R06-C04'))
        self.refuse(lambda r,p:r['continuingConditions'].update(firstWindowRecoveryScopeWidened=True))
        self.refuse(lambda r,p:r['priorReviewerStatementSource'].update(attribution='NEW_ENGINEERING_CREDENTIAL'))

    def test_proposal_cannot_silently_apply_or_grant_more_authority(self):
        for flag in ('canonicalBaselineApplied','caseBaselineUpdated','conditionDispositionsChanged',
                     'currentExecutionAuthorityGranted','independentCertification','domainAdmission'):
            self.refuse(lambda r,p:p.update({flag:True}))
        self.refuse(lambda r,p:p.update(status='APPLIED'))
        self.refuse(lambda r,p:p.update(sourceAcceptanceCaseBaselineSHA256='0'*64))

    def test_other_cases_and_general_pass_counts_preserved(self):
        self.refuse(lambda r,p:p['cases'][1].update(proposedScopedStatus='ACCEPTED_NOMINAL_WORKFLOW_PROOF_WITH_CONTINUING_CONDITIONS'))
        self.refuse(lambda r,p:p['cases'][0].update(generalAcceptanceStatus='PASS'))
        self.refuse(lambda r,p:p['cases'].pop())
        self.refuse(lambda r,p:p['summary'].update(generalAcceptancePassesAdded=1))

    def test_stale_receipt_or_missing_nominal_acceptance_refused(self):
        self.refuse(lambda r,p:p.update(ownerAcceptanceReceiptSHA256='0'*64))
        self.refuse(lambda r,p:r.update(caseAcceptedForNominalWorkflowProof=False))

    def test_applied_scoped_baseline_preserves_canonical_baseline(self):
        value=json.loads(BASELINE['TARGET'].read_text())
        result=BASELINE['verify'](self.receipt,self.proposal,value)
        self.assertTrue(result['scopedBaselineApplied']);self.assertFalse(result['canonicalAcceptanceBaselineChanged'])
        self.assertEqual(sum(r['scopedStatus'].startswith('ACCEPTED_') for r in value['cases']),1)

    def test_scoped_application_cannot_expand_to_authority_or_canonical_status(self):
        original=json.loads(BASELINE['TARGET'].read_text())
        for flag in ('canonicalAcceptanceBaselineChanged','defaultTrustPolicyChanged','currentExecutionAuthorityGranted','independentCertification','domainAdmission'):
            value=deepcopy(original);value[flag]=True
            with self.assertRaises(ValueError):BASELINE['verify'](self.receipt,self.proposal,value)

    def test_applied_baseline_rejects_stale_receipt_and_proposal(self):
        for field in ('ownerAcceptanceReceiptSHA256','baselineProposalSHA256','acceptedExecutionId'):
            value=json.loads(BASELINE['TARGET'].read_text());value[field]='stale'
            with self.assertRaises(ValueError):BASELINE['verify'](self.receipt,self.proposal,value)

    def test_applied_baseline_cannot_promote_other_cases(self):
        value=json.loads(BASELINE['TARGET'].read_text());value['cases'][1]['generalAcceptanceStatus']='PASS'
        with self.assertRaises(ValueError):BASELINE['verify'](self.receipt,self.proposal,value)


if __name__=='__main__':unittest.main()
