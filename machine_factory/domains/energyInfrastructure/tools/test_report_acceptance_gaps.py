"""Reconciliation integrity must never promote partial probes or invent approval."""
from copy import deepcopy
import hashlib,json,shutil,tempfile,unittest
from pathlib import Path
from report_acceptance_gaps import ROOT,report

class ReconciliationTests(unittest.TestCase):
    def fixture(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        root=Path(temporary.name)/'domain';root.mkdir()
        for folder in ('acceptance','assets'):shutil.copytree(ROOT/folder,root/folder)
        shutil.copy2(ROOT/'standards-inventory.json',root/'standards-inventory.json')
        return root

    def change(self,root,name,mutate):
        path=root/name;value=json.loads(path.read_text());mutate(value);path.write_text(json.dumps(value))

    def test_current_reconciliation_preserves_candidate_and_admission_distinction(self):
        result=report()
        self.assertEqual(result['candidateCounts'],{'EXECUTED_PASS_PENDING_REVIEW':5,'EXECUTED_FAIL':0,'BLOCKED_NOT_EXECUTED':38})
        self.assertEqual(result['historicalFailedCaseIds'],['AC33'])
        self.assertEqual(result['additionalCompleteCasePassesFromSupportingProbes'],0)
        self.assertEqual(result['independentlyAdmittedCaseCount'],0)
        self.assertFalse(result['authenticAdmissionVerified']);self.assertFalse(result['caseBaselineUpdated'])
        self.assertEqual(result['formalDependencyRoot']['issueId'],'EI04')
        self.assertEqual(result['immediateExecutableNextStep']['caseId'],'AC01')
        self.assertEqual(result['localEvidence'][0]['status'],'NOT_CHECKED')

    def test_supporting_native_probe_cannot_promote_any_complete_case(self):
        root=self.fixture()
        self.change(root,'acceptance/evidence-reconciliation.json',lambda x:x['cases'][18].update(assessment='INDEXED_HISTORICAL_PASS_PENDING_REVIEW'))
        with self.assertRaisesRegex(ValueError,'cannot promote'):report(root)

    def test_case_or_workstream_omission_is_rejected(self):
        for field in ('cases','workstreams'):
            root=self.fixture();self.change(root,'acceptance/evidence-reconciliation.json',lambda x:x[field].pop())
            with self.assertRaises(ValueError):report(root)

    def test_criteria_cannot_be_dropped_or_tagged_closed_while_issue_open(self):
        for mutation in (lambda x:x['workstreams'][3]['criteria'].pop(),
                         lambda x:x['workstreams'][3]['criteria'][0].update(closureAssessment='ISSUE_CLOSED_NOT_REAUDITED')):
            root=self.fixture();self.change(root,'acceptance/evidence-reconciliation.json',mutation)
            with self.assertRaisesRegex(ValueError,'criteria dropped or closure fabricated'):report(root)

    def test_original_input_change_requires_explicit_reconciliation(self):
        root=self.fixture();self.change(root,'acceptance/cases.json',lambda x:x['cases'][0].update(passCriteria='weakened'))
        with self.assertRaisesRegex(ValueError,'source changed'):report(root)

    def test_forge_snapshot_or_supporting_record_mutation_is_rejected(self):
        for name in ('acceptance/issue-state-observation.json','acceptance/ei05-node-release-signature.json'):
            root=self.fixture();path=root/name;path.write_text(path.read_text()+' ')
            with self.assertRaisesRegex(ValueError,'digest differs'):report(root)

    def test_admission_claim_or_zero_entry_requirement_cannot_be_changed(self):
        for mutation in (lambda x:x.update(authenticAdmissionVerified=True),
                         lambda x:x['cases'][9].update(zeroAdapterEntryRequired=False),
                         lambda x:x['cases'][0].update(admissionStatus='ADMITTED')):
            root=self.fixture();self.change(root,'acceptance/evidence-reconciliation.json',mutation)
            with self.assertRaises(ValueError):report(root)

    def test_missing_local_evidence_is_not_silently_replaced(self):
        root=self.fixture()
        self.assertEqual(report(root)['localEvidence'][0]['status'],'NOT_CHECKED')
        with self.assertRaisesRegex(ValueError,'missing or changed'):
            report(root,verify_local=True,repository_root=root.parent)

    def test_local_evidence_path_escape_is_rejected_even_without_read(self):
        root=self.fixture()
        self.change(root,'acceptance/evidence-reconciliation.json',lambda x:x['evidence'][-1].update(path='reports/../../outside'))
        with self.assertRaisesRegex(ValueError,'Unsafe'):report(root)

if __name__=='__main__':unittest.main()
