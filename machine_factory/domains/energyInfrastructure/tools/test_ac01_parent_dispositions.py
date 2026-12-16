"""Owner workflow proof is distinct from credentials, execution and admission."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from review_ac01_parent_dispositions import ROOT, STATUS, RECEIPTS, read, validate, build, check
from build_ac01_parent_packets import PREFIX, REHEARSAL


class ParentDispositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.repo=Path(cls.temp.name)/'repo';cls.root=cls.repo/PREFIX
        shutil.copytree(ROOT,cls.root,ignore=shutil.ignore_patterns('node_modules','__pycache__'))
        for name in [REHEARSAL,'docs/handoffs/energy-infrastructure/r01-c02-boundary-evidence.json','docs/handoffs/energy-infrastructure/r06-nominal-reconciliation-evidence.json']:
            dst=cls.repo/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT.parents[2]/name,dst)
        cls.receipt=read(cls.root,RECEIPTS[0])[0]

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def refuse(self,edit,receipt=None):
        value=deepcopy(self.receipt if receipt is None else receipt);edit(value)
        with self.assertRaises(ValueError):validate(value,self.root)

    def test_exact_owner_response_and_purpose_preserved(self):
        self.assertEqual(validate(self.receipt,self.root)['reviewId'],'R02')
        self.assertEqual(self.receipt['explicitRationaleResponse'],'approved for purposes of proof of entire workflow of domain acceptance')
        self.assertFalse(self.receipt['engineeringCompetenceEstablished'])
        self.assertIsNone(self.receipt['relevantExperienceProvided'])

    def test_current_view_distinguishes_workflow_from_historical_reviews(self):
        value=build(self.root)
        self.assertEqual(value['ownerWorkflowDecisionsRecorded'],7)
        self.assertEqual(value['pendingWorkflowProofReviews'],[])
        self.assertEqual(len(value['historicalEngineeringReviewsPending']),7)
        self.assertFalse(value['executionAuthorized']);self.assertFalse(value['domainAdmission'])

    def test_no_runtime_certification_or_baseline_promotion(self):
        for flag in ['executionAuthorized','completeCaseExecuted','caseBaselineUpdated','caseAccepted',
                     'independentReviewCompleted','signingAuthorityEnrolled','signedCertificateIssued','domainAdmission']:
            with self.subTest(flag=flag):self.refuse(lambda v:v.update({flag:True}))

    def test_no_invented_competence_or_changed_rationale(self):
        self.refuse(lambda v:v.update(engineeringCompetenceEstablished=True))
        self.refuse(lambda v:v.update(relevantExperienceProvided='Invented professional credentials'))
        self.refuse(lambda v:v.update(explicitRationaleResponse='Approve physical performance'))

    def test_exact_request_identity_scope_and_model_required(self):
        self.refuse(lambda v:v.update(requestPacketSHA256='0'*64))
        self.refuse(lambda v:v.update(reviewerIdentity='unappointed@example.org'))
        self.refuse(lambda v:v.update(acceptedScope='ALL_DOMAIN_CAPABILITIES'))
        self.refuse(lambda v:v['responseProfile'].update(settlingDeadlineMs=100))

    def test_c04_remains_open_and_existing_conditions_unchanged(self):
        self.refuse(lambda v:v['continuingConditionDispositions'][-1].update(status='SATISFIED'))
        self.refuse(lambda v:v.update(conditionClosureIssued=True))
        self.refuse(lambda v:v['continuingConditionDispositions'].pop())

    def test_status_promotion_refuses(self):
        path=self.root/STATUS;old=path.read_bytes();value=json.loads(old);value['executionAuthorized']=True;path.write_text(json.dumps(value))
        try:
            with self.assertRaises(ValueError):check(self.root)
        finally:path.write_bytes(old)

    def test_read_only_and_deterministic(self):
        names=['acceptance/ac01-engineering-review.json','acceptance/ac01-condition-decisions.json',
               'acceptance/cases.json','acceptance/ac01-complete-review-policy.json',*RECEIPTS]
        before=[(self.root/n).read_bytes() for n in names]
        self.assertEqual(build(self.root),build(self.root));self.assertEqual(check(self.root)['ownerWorkflowDecisionsRecorded'],7)
        self.assertEqual(before,[(self.root/n).read_bytes() for n in names])

    def test_r03_response_and_attributed_prior_purpose(self):
        receipt=read(self.root,RECEIPTS[1])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R03')
        self.assertEqual(receipt['explicitUserResponse'],'Accept nominal workflow-proof scope with continuing conditions')
        self.assertIsNone(receipt['explicitRationaleResponse'])
        self.assertEqual(receipt['purposeContextReceipt'],RECEIPTS[0])
        self.refuse(lambda v:v.update(explicitRationaleResponse=self.receipt['explicitRationaleResponse']),receipt)
        self.refuse(lambda v:v.update(purposeContextReceiptSHA256='0'*64),receipt)

    def test_r03_model_scope_and_c05_local_satisfaction_preserved(self):
        receipt=read(self.root,RECEIPTS[1])[0]
        rows={r['id']:r for r in receipt['continuingConditionDispositions']}
        self.assertEqual(rows['R03-C04']['status'],'OPEN');self.assertEqual(rows['R03-C05']['status'],'SATISFIED')
        self.refuse(lambda v:v['electricalProfile'].update(integrationStepMs=10),receipt)
        self.refuse(lambda v:v['continuingConditionDispositions'][3].update(status='SATISFIED'),receipt)
        self.refuse(lambda v:v['continuingConditionDispositions'][4].update(status='SATISFIED_ALL_PHYSICAL_ELECTRICAL_CLAIMS'),receipt)

    def test_r04_exact_metering_scope_and_open_c05(self):
        receipt=read(self.root,RECEIPTS[2])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R04')
        self.assertEqual(receipt['meteringBasis']['quantumWh'],'0.01')
        rows={r['id']:r for r in receipt['continuingConditionDispositions']}
        self.assertTrue(all(rows['R04-C%02d'%i]['status']=='ACKNOWLEDGED_ONGOING' for i in range(1,5)))
        self.assertEqual(rows['R04-C05']['status'],'OPEN')
        self.refuse(lambda v:v['continuingConditionDispositions'][4].update(status='SATISFIED'),receipt)

    def test_r04_cannot_widen_boundary_quantization_uncertainty_or_carbon(self):
        receipt=read(self.root,RECEIPTS[2])[0]
        for key,value in [('boundary','UPSTREAM_GRID'),('quantumWh','1'),
                          ('physicalMeasurementUncertainty','QUALIFIED'),('electricityCarbonIntensity','COMPUTED')]:
            with self.subTest(key=key):self.refuse(lambda v:v['meteringBasis'].update({key:value}),receipt)
        self.refuse(lambda v:v['meteringBasis'].update(differences='CROSS_EPOCH'),receipt)
        self.refuse(lambda v:v.update(purposeContextReceiptSHA256='0'*64),receipt)
        self.refuse(lambda v:v.update(explicitRationaleResponse='Invented additional statement'),receipt)

    def test_r05_exact_protection_basis_and_open_c05(self):
        receipt=read(self.root,RECEIPTS[3])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R05')
        self.assertEqual(receipt['protectionBasis']['discreteCutoffAfterTripMs'],725)
        self.assertEqual(receipt['protectionBasis']['islandFrequencyStatus'],'UNKNOWN')
        self.assertAlmostEqual(receipt['protectionBasis']['totalUnservedEnergyWhAtWindowEnd'],0.229166667,places=8)
        rows={r['id']:r for r in receipt['continuingConditionDispositions']}
        self.assertTrue(all(rows['R05-C%02d'%i]['status']=='ACKNOWLEDGED_ONGOING' for i in range(1,5)))
        self.assertEqual(rows['R05-C05']['status'],'OPEN')
        self.refuse(lambda v:v['continuingConditionDispositions'][4].update(status='SATISFIED'),receipt)

    def test_r05_no_changed_timing_loss_frequency_or_physical_qualification(self):
        receipt=read(self.root,RECEIPTS[3])[0]
        for key,value in [('seriesIsolationAfterTripMs',0),('mechanicalOpenAfterTripMs',0),
                          ('discreteCutoffAfterTripMs',1000),('totalUnservedEnergyWhAtWindowEnd',0),
                          ('criticalUnservedEnergyWhAtWindowEnd',0),('islandFrequencyStatus','60_HZ'),
                          ('physicalContactIndependenceQualified',True),('uninterruptedServiceQualified',True),
                          ('physicalProtectionPerformanceQualified',True),('gridFormingQualified',True)]:
            with self.subTest(key=key):self.refuse(lambda v:v['protectionBasis'].update({key:value}),receipt)
        self.refuse(lambda v:v.update(protectionAssessmentSHA256='0'*64),receipt)

    def test_r06_exact_lifecycle_and_existing_c04_satisfaction(self):
        receipt=read(self.root,RECEIPTS[4])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R06')
        self.assertEqual(receipt['serviceProfile']['sourceTTLms'],1000)
        self.assertEqual(receipt['lifecycleBasis']['utilityMaxAgeMs'],120000)
        self.assertEqual(len(receipt['lifecycleBasis']['clockDomains']),4)
        self.assertIn('DURABLE_ACK',receipt['lifecycleBasis']['requiredJoins'])
        self.assertIn('COMMITTED_READBACK',receipt['lifecycleBasis']['requiredJoins'])
        rows={r['id']:r for r in receipt['continuingConditionDispositions']}
        self.assertEqual(rows['R06-C04']['status'],'SATISFIED_EXACT_PINNED_NOMINAL_SCOPE')
        self.assertEqual(rows['R06-C05']['status'],'OPEN')

    def test_r06_no_collapsed_clocks_missing_joins_retry_or_regrant(self):
        receipt=read(self.root,RECEIPTS[4])[0]
        for key,value in [('sourceTTLms',2000),('maxCommandLifetimeMs',2000),('utilityMaxAgeMs',240000),
                          ('automaticRetryAllowed',True),('automaticRegrantAllowed',True),
                          ('committedCommandReplayAllowed',True),('ackFabricationAllowed',True),
                          ('oldAuthorityRestorationAllowed',True),('laterStepRecoveryQualified',True),
                          ('deployedRecoveryQualified',True)]:
            with self.subTest(key=key):self.refuse(lambda v:v['lifecycleBasis'].update({key:value}),receipt)
        self.refuse(lambda v:v['lifecycleBasis'].update(clockDomains=['ONE_SHARED_CLOCK']),receipt)
        self.refuse(lambda v:v['lifecycleBasis']['requiredJoins'].remove('COMMITTED_READBACK'),receipt)
        self.refuse(lambda v:v.update(utilitySourceSHA256='0'*64),receipt)

    def test_r06_no_c04_reopening_widening_or_c05_closure(self):
        receipt=read(self.root,RECEIPTS[4])[0]
        self.refuse(lambda v:v['continuingConditionDispositions'][3].update(status='OPEN'),receipt)
        self.refuse(lambda v:v['continuingConditionDispositions'][3].update(status='SATISFIED_ALL_DEPLOYED_RECOVERY'),receipt)
        self.refuse(lambda v:v['continuingConditionDispositions'][4].update(status='SATISFIED'),receipt)
        self.refuse(lambda v:v['lifecycleBasis'].update(acceptedRecoveryScope='ALL_STEPS'),receipt)
        self.refuse(lambda v:v.update(recoveryConditionReceiptSHA256='0'*64),receipt)
        self.refuse(lambda v:v['serviceProfile'].update(acceptedDomainActivationAllowed=True),receipt)

    def test_r07_exact_reposted_response_and_integration_scope(self):
        receipt=read(self.root,RECEIPTS[5])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R07')
        self.assertEqual(receipt['responseChannel'],'DIRECT_USER_CHAT_AFTER_REQUESTED_QUESTION_REPOST')
        self.assertEqual(len(receipt['applicabilitySelections']),11)
        self.assertEqual(receipt['integrationBasis']['qualifiedOasisOperations'],[])
        self.assertFalse(receipt['integrationBasis']['nativeSoapWsdlToolchainRequired'])
        rows={r['id']:r for r in receipt['continuingConditionDispositions']}
        self.assertTrue(all(rows['R07-C%02d'%i]['status']=='ACKNOWLEDGED_ONGOING' for i in range(1,5)))
        self.assertEqual(rows['R07-C05']['status'],'OPEN')

    def test_r07_no_conformance_certification_or_native_toolchain_promotion(self):
        receipt=read(self.root,RECEIPTS[5])[0]
        for key,value in [('qualifiedOasisOperations',['EiEvent']),('nativeSoapWsdlToolchainRequired',True),
                          ('specialistSoapWsdlRequiredWhenSelectedPeerNeedsIt',False),
                          ('normativeMappingEquivalenceQualified',True),('oasisWireConformanceQualified',True),
                          ('liveSpecialistCertificationQualified',True),('historicalAdvisoryIndependentOracle',True),
                          ('currentEndpointHealthChecked',True),('formalFsgimTextRequiredForCurrentImplementation',True),
                          ('deliveryModel','NATIVE_SOAP_TOOLCHAIN')]:
            with self.subTest(key=key):self.refuse(lambda v:v['integrationBasis'].update({key:value}),receipt)

    def test_r07_no_altered_applicability_missing_targets_or_c05_closure(self):
        receipt=read(self.root,RECEIPTS[5])[0]
        self.refuse(lambda v:v.update(applicabilitySupplementSHA256='0'*64),receipt)
        self.refuse(lambda v:v['applicabilitySelections'].pop('BACNET_MQTT'),receipt)
        self.refuse(lambda v:v['applicabilitySelections'].update(MCP_A2A='REQUIRED_LIVE_MODEL_FOR_THIS_RUNNER'),receipt)
        self.refuse(lambda v:v['continuingConditionDispositions'][4].update(status='SATISFIED'),receipt)
        self.refuse(lambda v:v.update(responseChannel='INFERRED_AGENT_APPROVAL'),receipt)

    def test_r08_preparation_only_and_exact_preceding_decisions(self):
        receipt=read(self.root,RECEIPTS[6])[0]
        self.assertEqual(validate(receipt,self.root)['reviewId'],'R08')
        self.assertEqual(receipt['priorWorkflowReviewStatus']['ownerWorkflowDecisionsRecorded'],6)
        self.assertEqual(receipt['priorWorkflowReviewStatus']['pendingWorkflowProofReviews'],['R08'])
        self.assertTrue(receipt['executionPreparationBasis']['exactExecutionContractRequired'])
        self.assertIsNone(receipt['nextReviewId'])
        self.assertFalse(receipt['executionAuthorized'])

    def test_r08_no_fixture_execution_review_or_acceptance_promotion(self):
        receipt=read(self.root,RECEIPTS[6])[0]
        for key,value in [('fixturePRE03ApprovalEstablished',True),('qualificationFixtureIsExecutionApproval',True),
                          ('allTenCriteriaRequired',False),('signedExecutionReviewRequired',False),
                          ('trustedReviewerEnrollmentRequired',False),('caseBaselineStatus','PASS'),
                          ('caseAcceptanceGranted',True),('independentEngineeringReviewEstablished',True),
                          ('automaticRetryAllowed',True)]:
            with self.subTest(key=key):self.refuse(lambda v:v['executionPreparationBasis'].update({key:value}),receipt)
        self.refuse(lambda v:v.update(fixtureEvidenceSHA256='0'*64),receipt)

    def test_r08_no_missing_changed_or_promoted_preceding_scope(self):
        receipt=read(self.root,RECEIPTS[6])[0]
        self.refuse(lambda v:v['priorWorkflowReviewStatus']['rows'].pop(),receipt)
        self.refuse(lambda v:v['priorWorkflowReviewStatus'].update(ownerWorkflowDecisionsRecorded=7),receipt)
        self.refuse(lambda v:v['priorWorkflowReviewStatus'].update(executionAuthorized=True),receipt)
        self.refuse(lambda v:v['priorWorkflowReviewStatus']['sourcePins'].update({RECEIPTS[0]:'0'*64}),receipt)
        self.refuse(lambda v:v.update(priorWorkflowReviewStatusFileSHA256='0'*64),receipt)

    def test_r08_no_execution_dependency_closure_or_source_substitution(self):
        receipt=read(self.root,RECEIPTS[6])[0]
        for index in [2,3,4]:
            self.refuse(lambda v:v['continuingConditionDispositions'][index].update(status='SATISFIED'),receipt)
        self.refuse(lambda v:v['completeRunnerSourcePins'].pop('tools/run_ac01_complete.py'),receipt)
        self.refuse(lambda v:v['completeRunnerSourcePins'].update({'tools/ac01_complete_validation.py':'0'*64}),receipt)
        self.refuse(lambda v:v.update(nextReviewId='R09'),receipt)


if __name__=='__main__':unittest.main()
