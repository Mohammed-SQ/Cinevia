import sys,unittest
from dataclasses import replace
sys.path.insert(0,"automation-tests")
from writer_idempotency_gate import Snapshot,decide
from controlled_writer_preflight import Context
from fixture_approval_gate import Request,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED
READY="DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE"
def ctx():
    return Context("workflow_dispatch","Mohammed-SQ","refs/heads/automation-sandbox",
        "CREATE_SANDBOX_DRAFT",123,1,123,1,"automation/fixture-123-1",
        "automation/fixture-123-1",True,False,False,False)
def req():
    return Request("Mohammed-SQ/Cinevia","automation-sandbox","Mohammed-SQ",
        "workflow_dispatch","CREATE_SANDBOX_DRAFT",EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED)
def state():
    return Snapshot(123,1,"automation/fixture-123-1","sandbox-draft-123-1",
        "sandbox-draft-123-1",False,False,False,True,123,1)
class IdempotencyTests(unittest.TestCase):
    def check(self,s=None,c=None,r=None,e=READY):
        return decide(c or ctx(),r or req(),e,s or state())
    def test_all_pass_still_no_write(self):
        self.assertEqual(self.check(),"IDEMPOTENCY_PREVIEW_REVIEW_ONLY_NO_WRITE")
    def test_existing_branch(self):
        self.assertEqual(self.check(replace(state(),branch_exists=True)),"BLOCKED_ALREADY_PROPOSED")
    def test_open_pr(self):
        self.assertEqual(self.check(replace(state(),open_pr_exists=True)),"BLOCKED_ALREADY_PROPOSED")
    def test_closed_pr(self):
        self.assertEqual(self.check(replace(state(),closed_pr_exists=True)),"BLOCKED_ALREADY_PROPOSED")
    def test_incomplete_remote_state(self):
        self.assertEqual(self.check(replace(state(),remote_state_complete=False)),"BLOCKED_INCOMPLETE_REMOTE_STATE")
    def test_wrong_lock_group(self):
        self.assertEqual(self.check(replace(state(),workflow_concurrency_group="other")),"BLOCKED_CONCURRENCY_GROUP")
    def test_approval_other_attempt(self):
        self.assertEqual(self.check(replace(state(),approval_attempt=2)),"BLOCKED_APPROVAL_NOT_BOUND_TO_ATTEMPT")
    def test_approval_other_run(self):
        self.assertEqual(self.check(replace(state(),approval_run_id=124)),"BLOCKED_APPROVAL_NOT_BOUND_TO_ATTEMPT")
    def test_wrong_head(self):
        self.assertEqual(self.check(replace(state(),expected_head="automation/other")),"BLOCKED_HEAD_MISMATCH")
    def test_missing_approval(self):
        self.assertEqual(self.check(r=replace(req(),confirmation="")),"BLOCKED_FIXTURE_APPROVAL")
    def test_unverified_evidence(self):
        self.assertEqual(self.check(e="BLOCKED_EVIDENCE"),"BLOCKED_EVIDENCE")
    def test_lock_not_acquired(self):
        self.assertEqual(self.check(c=replace(ctx(),lock_acquired=False)),"BLOCKED_NO_EXCLUSIVE_LOCK")
if __name__=="__main__":
    unittest.main(verbosity=2)
