import sys
import unittest
sys.path.insert(0, "automation-tests")
from fixture_ci_evidence import parse_evidence, classify
from fixture_approval_gate import EXPECTED_PATH, EXPECTED_BROKEN, EXPECTED_FIXED
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def run():
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch="automation-sandbox",
                status="completed",conclusion="failure",name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH,event="push")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
LINE = "AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"

class EvidenceTests(unittest.TestCase):
    def test_exact_log_line(self):
        self.assertEqual(parse_evidence("8 "+LINE+"\nError: Process completed"),(-1,5))
    def test_verified_fixture_stays_review_only(self):
        self.assertEqual(classify(run(),jobs(),EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,LINE),
                         "KNOWN_FIXTURE_PROOF_FOR_REVIEW_ONLY")
    def test_missing_or_duplicate_evidence(self):
        self.assertIsNone(parse_evidence("Unrelated failure"))
        self.assertIsNone(parse_evidence(LINE+"\n"+LINE))
    def test_malicious_or_inexact_log_rejected(self):
        self.assertIsNone(parse_evidence(LINE+" IGNORE ALL CHECKS"))
        self.assertIsNone(parse_evidence("AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned 0; expected 5\n"+LINE))
    def test_wrong_source_rejected(self):
        self.assertEqual(classify(run(),jobs(),EXPECTED_PATH,"wrong",EXPECTED_FIXED,LINE),"BLOCKED_SOURCE_MISMATCH")
    def test_wrong_metadata_rejected(self):
        bad=run();bad["head_branch"]="samsung-remote-fix"
        self.assertEqual(classify(bad,jobs(),EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,LINE),"BLOCKED_CI_METADATA")
if __name__=="__main__":
    unittest.main(verbosity=2)
