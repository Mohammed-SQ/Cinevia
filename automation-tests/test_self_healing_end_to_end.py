"""Read-only end-to-end decision tests; no GitHub writes."""
import sys
import unittest
from dataclasses import replace
sys.path.insert(0, "automation-tests")
from proposal_handoff_gate import decide
from fixture_approval_gate import Request, decision, EXPECTED_BROKEN, EXPECTED_FIXED, EXPECTED_PATH, CONFIRMATION
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def failure():
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"}, head_branch="automation-sandbox",
                status="completed", conclusion="failure", name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH, event="push")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
def fixture():
    return Request("Mohammed-SQ/Cinevia","automation-sandbox","Mohammed-SQ",
                   "workflow_dispatch",CONFIRMATION,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED)

class EndToEnd(unittest.TestCase):
    def test_historical_failure_never_proceeds_to_proposal(self):
        self.assertEqual(decide(49921217848,failure(),jobs()),"BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_approval_does_not_override_unverified_root_cause(self):
        self.assertEqual(decide(49921217848,failure(),jobs(),False,True),"BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_known_fixture_requires_explicit_approval(self):
        self.assertEqual(decision(replace(fixture(),confirmation="")),"BLOCKED_APPROVAL_REQUIRED")
        self.assertEqual(decision(fixture()),"SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW")
    def test_duplicate_fixture_is_blocked(self):
        self.assertEqual(decision(replace(fixture(),already_proposed=True)),"BLOCKED_DUPLICATE")
    def test_unknown_failure_and_wrong_fixture_blocked(self):
        self.assertEqual(decide(42,failure(),jobs(),True,True),"BLOCKED_UNKNOWN_FAILURE")
        self.assertEqual(decision(replace(fixture(),target_path="webapp/index.html")),"BLOCKED_CONTEXT")

if __name__ == "__main__":
    unittest.main(verbosity=2)
