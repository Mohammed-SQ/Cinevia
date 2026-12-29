import sys
import unittest
sys.path.insert(0,"automation-tests")
from fixture_attempt_log_reader import select_evidence
from ci_failure_draft_gate import ALLOWED_WORKFLOW,ALLOWED_WORKFLOW_PATH
def run():
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch="automation-sandbox",
                status="completed",conclusion="failure",name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH,event="push")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
LINE="AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"
class AttemptTests(unittest.TestCase):
    def test_known_evidence(self):
        self.assertEqual(select_evidence(run(),jobs(),LINE,2,2),"FIXTURE_EVIDENCE_FOR_REVIEW_ONLY")
    def test_wrong_attempt(self):
        self.assertEqual(select_evidence(run(),jobs(),LINE,2,1),"BLOCKED_ATTEMPT_MISMATCH")
    def test_wrong_branch(self):
        r=run();r["head_branch"]="samsung-remote-fix"
        self.assertEqual(select_evidence(r,jobs(),LINE,2,2),"BLOCKED_CI_METADATA")
    def test_missing_evidence(self):
        self.assertEqual(select_evidence(run(),jobs(),"unrelated",2,2),"BLOCKED_MISSING_OR_AMBIGUOUS_EVIDENCE")
    def test_duplicate_evidence(self):
        self.assertEqual(select_evidence(run(),jobs(),LINE+"\n"+LINE,2,2),"BLOCKED_MISSING_OR_AMBIGUOUS_EVIDENCE")
if __name__=="__main__":
    unittest.main(verbosity=2)
