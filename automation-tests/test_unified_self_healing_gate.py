import sys
import unittest
from dataclasses import replace
sys.path.insert(0, "automation-tests")
from unified_self_healing_gate import evaluate
from fixture_approval_gate import Request, EXPECTED_PATH, EXPECTED_BROKEN, EXPECTED_FIXED, CONFIRMATION
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def run():
    return dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch="automation-sandbox",
                status="completed",conclusion="failure",name=ALLOWED_WORKFLOW,
                path=ALLOWED_WORKFLOW_PATH,event="push")
def jobs():
    return [dict(name="repair-test",status="completed",conclusion="failure",
                 steps=[dict(name="Run self-healing test",conclusion="failure")])]
def request():
    return Request("Mohammed-SQ/Cinevia","automation-sandbox","Mohammed-SQ",
                   "workflow_dispatch",CONFIRMATION,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED)

class UnifiedGateTests(unittest.TestCase):
    def test_historical_failure_stays_blocked(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),request()),"BLOCKED_HANDOFF:BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_approval_cannot_override_unverified_cause(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),request(),False,True),"BLOCKED_HANDOFF:BLOCKED_ROOT_CAUSE_UNVERIFIED")
    def test_no_approval_is_blocked(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),request(),True,False),"BLOCKED_HANDOFF:BLOCKED_APPROVAL_REQUIRED")
    def test_duplicate_is_blocked(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),replace(request(),already_proposed=True),True,True),"BLOCKED_FIXTURE:BLOCKED_DUPLICATE")
    def test_wrong_fixture_is_blocked(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),replace(request(),before="unknown"),True,True),"BLOCKED_FIXTURE:BLOCKED_UNVERIFIED_FIXTURE")
    def test_even_all_conditions_cannot_write(self):
        self.assertEqual(evaluate(49921217848,run(),jobs(),request(),True,True),"REVIEW_ONLY_NO_WRITE")
    def test_unknown_run_is_blocked(self):
        self.assertEqual(evaluate(123,run(),jobs(),request(),True,True),"BLOCKED_HANDOFF:BLOCKED_UNKNOWN_FAILURE")

if __name__=="__main__":
    unittest.main(verbosity=2)
