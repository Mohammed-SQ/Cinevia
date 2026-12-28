import sys
import unittest
sys.path.insert(0, "automation-tests")
from proposal_handoff_gate import decide
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def run():
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"}, head_branch="automation-sandbox",
                status="completed", conclusion="failure", name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH, event="push")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
class HandoffTests(unittest.TestCase):
    def test_historical_failure_blocks_without_root_cause(self):
        self.assertEqual(decide(49921217848,run(),jobs()),"BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_approval_alone_cannot_bypass_root_cause(self):
        self.assertEqual(decide(49921217848,run(),jobs(),explicit_approval=True),"BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_root_cause_alone_cannot_bypass_approval(self):
        self.assertEqual(decide(49921217848,run(),jobs(),root_cause_verified=True),"BLOCKED_APPROVAL_REQUIRED")
    def test_even_both_require_manual_review(self):
        self.assertEqual(decide(49921217848,run(),jobs(),True,True),"MANUAL_REVIEW_REQUIRED")
    def test_unknown_failure_blocked(self):
        self.assertEqual(decide(42,run(),jobs(),True,True),"BLOCKED_UNKNOWN_FAILURE")
if __name__=="__main__":
    unittest.main(verbosity=2)
