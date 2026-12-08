from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from review_ac01_r08 import ROOT, HISTORICAL_SHA, sha, audit_assessment, validate_workplan


class EvidenceReviewTests(unittest.TestCase):
    def test_evidence_pin_matches_retained_summary(self):
        summary=json.loads((ROOT/'acceptance/ac01-engineering-evidence-summary.json').read_text())
        self.assertEqual(HISTORICAL_SHA,summary['reportSHA256'])

    def test_each_prior_assessment_chain(self):
        request=json.loads((ROOT/'acceptance/ac01-engineering-review.json').read_text())
        pin=sha(json.dumps(request['sourcePins'],sort_keys=True,separators=(',',':')).encode())
        for decision in request['decisions'][:7]:self.assertEqual(audit_assessment(ROOT,decision,pin)['reportAndSourceIntegrity'],'PASS')

    def test_altered_report_or_worksheet_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'tools').mkdir();(root/'tools/review_ac01_r01.py').write_text('fixture')
            report={'worksheetSHA256':sha(b'fixture'),'inputSourcePinsSHA256':'pins','completeCaseExecuted':False,'domainAdmission':False}
            raw=json.dumps(report).encode();(root/'report.json').write_bytes(raw);(root/'brief.md').write_text('fixture brief')
            decision={'id':'R01','disposition':'PENDING','technicalAssessment':{'report':'report.json','reportSHA256':sha(raw),'document':'brief.md'}}
            audit_assessment(root,decision,'pins')
            (root/'report.json').write_bytes(raw+b' ')
            with self.assertRaises(ValueError):audit_assessment(root,decision,'pins')
            (root/'report.json').write_bytes(raw);(root/'tools/review_ac01_r01.py').write_text('changed')
            with self.assertRaises(ValueError):audit_assessment(root,decision,'pins')

    def test_plan_cannot_issue_acceptance_or_retry(self):
        plan=json.loads((ROOT/'acceptance/ac01-r08-rerun-workplan.json').read_text());validate_workplan(plan)
        for field in ['completeRunnerAvailable','completeCaseExecuted','domainAdmission','automaticRetryAllowed','signedCertificateIssued']:
            changed=deepcopy(plan);changed[field]=True
            with self.assertRaises(ValueError):validate_workplan(changed)

    def test_missing_gate_refused(self):
        plan=json.loads((ROOT/'acceptance/ac01-r08-rerun-workplan.json').read_text());plan['steps'].pop()
        with self.assertRaises(ValueError):validate_workplan(plan)


if __name__=='__main__':unittest.main()
