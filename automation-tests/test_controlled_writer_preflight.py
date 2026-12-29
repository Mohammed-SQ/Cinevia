import sys,unittest
from dataclasses import replace
sys.path.insert(0,"automation-tests")
from controlled_writer_preflight import Context,preflight
from fixture_approval_gate import Request,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED

def ctx():
    return Context("workflow_dispatch","Mohammed-SQ","refs/heads/automation-sandbox",
                   "CREATE_SANDBOX_DRAFT",123,1,123,1,"automation/fixture-123-1",
                   "automation/fixture-123-1",True,False,False,False)
def req():
    return Request("Mohammed-SQ/Cinevia","automation-sandbox","Mohammed-SQ",
                   "workflow_dispatch","CREATE_SANDBOX_DRAFT",EXPECTED_PATH,
                   EXPECTED_BROKEN,EXPECTED_FIXED)
READY="DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE"
class PreflightTests(unittest.TestCase):
    def test_all_conditions_still_no_write(self):
        self.assertEqual(preflight(ctx(),req(),READY),"PREFLIGHT_PASSED_REVIEW_ONLY_NO_WRITE")
    def test_no_lock(self):
        self.assertEqual(preflight(replace(ctx(),lock_acquired=False),req(),READY),"BLOCKED_NO_EXCLUSIVE_LOCK")
    def test_existing_branch(self):
        self.assertEqual(preflight(replace(ctx(),existing_branch=True),req(),READY),"BLOCKED_EXISTING_PROPOSAL")
    def test_existing_pr(self):
        self.assertEqual(preflight(replace(ctx(),existing_open_pr=True),req(),READY),"BLOCKED_EXISTING_PROPOSAL")
    def test_historical_proposal(self):
        self.assertEqual(preflight(replace(ctx(),prior_proposal=True),req(),READY),"BLOCKED_EXISTING_PROPOSAL")
    def test_wrong_attempt(self):
        self.assertEqual(preflight(replace(ctx(),attempt=2),req(),READY),"BLOCKED_ATTEMPT")
    def test_wrong_head(self):
        self.assertEqual(preflight(replace(ctx(),proposed_head="main"),req(),READY),"BLOCKED_HEAD")
    def test_no_approval(self):
        self.assertEqual(preflight(replace(ctx(),confirmation=""),req(),READY),"BLOCKED_CONTEXT_OR_APPROVAL")
    def test_unverified_evidence(self):
        self.assertEqual(preflight(ctx(),req(),"BLOCKED_EVIDENCE"),"BLOCKED_EVIDENCE")
    def test_wrong_fixture(self):
        self.assertEqual(preflight(ctx(),replace(req(),after="wrong"),READY),"BLOCKED_FIXTURE_APPROVAL")
if __name__=="__main__":
    unittest.main(verbosity=2)
