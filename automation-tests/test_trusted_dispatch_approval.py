import sys,unittest
from dataclasses import replace
sys.path.insert(0,"automation-tests")
from trusted_dispatch_approval import Dispatch,verify
def valid():
    return Dispatch("Mohammed-SQ/Cinevia","Mohammed-SQ","Mohammed-SQ",
        "workflow_dispatch","refs/heads/automation-controller",
        "Mohammed-SQ/Cinevia/.github/workflows/sandbox-concurrency-guard.yml@refs/heads/automation-controller",
        123,1,123,1,"CREATE_SANDBOX_DRAFT")
class ApprovalTests(unittest.TestCase):
    def test_valid_is_review_only(self):
        self.assertEqual(verify(valid()),"TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE")
    def test_wrong_actor(self):
        self.assertEqual(verify(replace(valid(),actor="other")),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_rerun_by_other_actor(self):
        self.assertEqual(verify(replace(valid(),triggering_actor="other")),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_event(self):
        self.assertEqual(verify(replace(valid(),event_name="pull_request")),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_ref(self):
        self.assertEqual(verify(replace(valid(),ref="refs/heads/main")),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_workflow(self):
        self.assertEqual(verify(replace(valid(),workflow_ref="other")),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_attempt(self):
        self.assertEqual(verify(replace(valid(),approved_attempt=2)),"BLOCKED_APPROVAL_ATTEMPT_MISMATCH")
    def test_wrong_run(self):
        self.assertEqual(verify(replace(valid(),approved_run_id=124)),"BLOCKED_APPROVAL_ATTEMPT_MISMATCH")
    def test_zero_run(self):
        self.assertEqual(verify(replace(valid(),target_run_id=0)),"BLOCKED_INVALID_ATTEMPT")
    def test_missing_confirmation(self):
        self.assertEqual(verify(replace(valid(),confirmation="")),"BLOCKED_EXPLICIT_APPROVAL_REQUIRED")
if __name__=="__main__":unittest.main(verbosity=2)
