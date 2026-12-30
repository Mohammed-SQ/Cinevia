import sys,unittest
from dataclasses import replace
sys.path.insert(0,"automation-tests")
from replay_prewrite_guard import Approval,State,evaluate
def approval():
    return Approval(123,1,"approval-123-1","Mohammed-SQ","CREATE_SANDBOX_DRAFT")
def state():
    return State(True,frozenset(),"REMOTE_STATE_REVIEW_ONLY_NO_WRITE",
        "DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE","sandbox-draft-123-1",True)
class ReplayTests(unittest.TestCase):
    def test_eligible_still_no_write(self):
        self.assertEqual(evaluate(approval(),state()),"PREWRITE_PREVIEW_ONLY_NO_AUTHORIZATION")
    def test_replay(self):
        self.assertEqual(evaluate(approval(),replace(state(),used_approval_ids=frozenset({"approval-123-1"}))),"BLOCKED_REPLAY")
    def test_unknown_ledger(self):
        self.assertEqual(evaluate(approval(),replace(state(),ledger_complete=False)),"BLOCKED_LEDGER_UNKNOWN")
    def test_no_lock(self):
        self.assertEqual(evaluate(approval(),replace(state(),lock_enforced=False)),"BLOCKED_CONCURRENCY_UNVERIFIED")
    def test_wrong_group(self):
        self.assertEqual(evaluate(approval(),replace(state(),concurrency_group="other")),"BLOCKED_CONCURRENCY_UNVERIFIED")
    def test_remote_duplicate(self):
        self.assertEqual(evaluate(approval(),replace(state(),remote_state="BLOCKED_EXISTING_PROPOSAL")),"BLOCKED_REMOTE_STATE")
    def test_unverified_evidence(self):
        self.assertEqual(evaluate(approval(),replace(state(),evidence_state="BLOCKED_EVIDENCE")),"BLOCKED_EVIDENCE")
    def test_wrong_actor(self):
        self.assertEqual(evaluate(replace(approval(),actor="other"),state()),"BLOCKED_INVALID_APPROVAL")
    def test_missing_confirmation(self):
        self.assertEqual(evaluate(replace(approval(),confirmation=""),state()),"BLOCKED_INVALID_APPROVAL")
    def test_invalid_attempt(self):
        self.assertEqual(evaluate(replace(approval(),attempt=0),state()),"BLOCKED_INVALID_APPROVAL")
    def test_missing_id(self):
        self.assertEqual(evaluate(replace(approval(),approval_id=""),state()),"BLOCKED_INVALID_APPROVAL")
if __name__=="__main__": unittest.main(verbosity=2)
