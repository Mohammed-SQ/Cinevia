import sys,unittest
from dataclasses import replace
sys.path.insert(0,"automation-tests")
from new_failure_e2e_gate import Evidence,decide
GOOD=Evidence(True,True,True,True,False,True)
class Tests(unittest.TestCase):
    def test_all_verified(self):self.assertEqual(decide(GOOD),"ELIGIBLE_FOR_SEPARATELY_APPROVED_DRAFT_WRITER")
    def test_no_failure(self):self.assertEqual(decide(replace(GOOD,failed_run_verified=False)),"BLOCKED_UNVERIFIED_FAILURE")
    def test_no_approval(self):self.assertEqual(decide(replace(GOOD,human_approved=False)),"BLOCKED_NO_APPROVAL")
    def test_wrong_target(self):self.assertEqual(decide(replace(GOOD,sandbox_only=False)),"BLOCKED_NON_SANDBOX_TARGET")
    def test_bad_patch(self):self.assertEqual(decide(replace(GOOD,exact_patch_verified=False)),"BLOCKED_UNVERIFIED_PATCH")
    def test_duplicate(self):self.assertEqual(decide(replace(GOOD,duplicate_draft_found=True)),"REUSE_EXISTING_DRAFT_NO_WRITE")
    def test_no_reservation(self):self.assertEqual(decide(replace(GOOD,atomic_reservation_created=False)),"BLOCKED_NO_RESERVATION")
if __name__=="__main__":unittest.main(verbosity=2)
