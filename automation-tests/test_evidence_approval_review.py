import sys
import unittest
sys.path.insert(0,"automation-tests")
from evidence_approval_review import evaluate
from fixture_approval_gate import Request,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED
from ci_failure_draft_gate import ALLOWED_WORKFLOW,ALLOWED_WORKFLOW_PATH

LINE="2026-12-29T22:15:30.1234567Z AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"
def run(branch="automation-sandbox"):
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch=branch,
                status="completed",conclusion="failure",name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH,event="workflow_dispatch")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
def request(approval="CREATE_SANDBOX_DRAFT",duplicate=False):
    return Request(repo="Mohammed-SQ/Cinevia",branch="automation-sandbox",
                   actor="Mohammed-SQ",event="workflow_dispatch",confirmation=approval,
                   target_path=EXPECTED_PATH,before=EXPECTED_BROKEN,after=EXPECTED_FIXED,
                   already_proposed=duplicate)
class ReviewTests(unittest.TestCase):
    def test_all_conditions_still_review_only(self):
        self.assertEqual(evaluate(run(),jobs(),LINE,request(),1,1),"MANUAL_REVIEW_ONLY_NO_WRITE")
    def test_pr82_branch_never_authorizes(self):
        self.assertEqual(evaluate(run("test/fixture-test-target-wiring"),jobs(),LINE,request(),1,1),"BLOCKED_CI_CONTEXT")
    def test_missing_approval(self):
        self.assertIn("BLOCKED_APPROVAL",evaluate(run(),jobs(),LINE,request(""),1,1))
    def test_duplicate(self):
        self.assertIn("BLOCKED_DUPLICATE",evaluate(run(),jobs(),LINE,request(duplicate=True),1,1))
    def test_attempt_mismatch(self):
        self.assertEqual(evaluate(run(),jobs(),LINE,request(),2,1),"BLOCKED_ATTEMPT")
    def test_missing_evidence(self):
        self.assertEqual(evaluate(run(),jobs(),"unrelated",request(),1,1),"BLOCKED_EVIDENCE")
    def test_duplicate_evidence(self):
        self.assertEqual(evaluate(run(),jobs(),LINE+"\n"+LINE,request(),1,1),"BLOCKED_EVIDENCE")
if __name__=="__main__":
    unittest.main(verbosity=2)
