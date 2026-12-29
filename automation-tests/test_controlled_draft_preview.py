import sys
import unittest
sys.path.insert(0,"automation-tests")
from controlled_draft_preview import preview
from fixture_approval_gate import Request,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED
from ci_failure_draft_gate import ALLOWED_WORKFLOW,ALLOWED_WORKFLOW_PATH

LOG="2026-12-29T22:15:30.1234567Z AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"
def run(branch="automation-sandbox"):
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch=branch,
                status="completed",conclusion="failure",name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH,event="workflow_dispatch")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
def req(approval="CREATE_SANDBOX_DRAFT",duplicate=False):
    return Request(repo="Mohammed-SQ/Cinevia",branch="automation-sandbox",
                   actor="Mohammed-SQ",event="workflow_dispatch",confirmation=approval,
                   target_path=EXPECTED_PATH,before=EXPECTED_BROKEN,after=EXPECTED_FIXED,
                   already_proposed=duplicate)
class PreviewTests(unittest.TestCase):
    def test_ready_still_no_write(self):
        self.assertEqual(preview(run(),jobs(),LOG,req(),1,1),"DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE")
    def test_pr82_branch_blocked(self):
        self.assertIn("BLOCKED_CI_CONTEXT",preview(run("test/fixture-test-target-wiring"),jobs(),LOG,req(),1,1))
    def test_approval_required(self):
        self.assertIn("BLOCKED_APPROVAL",preview(run(),jobs(),LOG,req(""),1,1))
    def test_duplicate_blocked(self):
        self.assertIn("BLOCKED_DUPLICATE",preview(run(),jobs(),LOG,req(duplicate=True),1,1))
    def test_attempt_mismatch(self):
        self.assertIn("BLOCKED_ATTEMPT",preview(run(),jobs(),LOG,req(),2,1))
    def test_unverified_log(self):
        self.assertIn("BLOCKED_EVIDENCE",preview(run(),jobs(),"unrelated",req(),1,1))
if __name__=="__main__":
    unittest.main(verbosity=2)
