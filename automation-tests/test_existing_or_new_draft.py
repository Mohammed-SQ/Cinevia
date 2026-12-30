import sys,unittest
sys.path.insert(0,"automation-tests")
from existing_or_new_draft import decide
from existing_draft_handoff import EXPECTED_DIFF
def pr():
    return dict(state="open",draft=True,merged=False,base="automation-sandbox",
        head="automation/self-healing-fixture-draft",
        head_repo_full_name="Mohammed-SQ/Cinevia",changed_files=1,commits=1)
class Tests(unittest.TestCase):
    def test_reuse_verified(self):
        self.assertEqual(decide(pr(),EXPECTED_DIFF,True,"BLOCKED_DUPLICATE"),"EXISTING_DRAFT_REUSE_NO_WRITE")
    def test_reject_wrong_diff(self):
        self.assertTrue(decide(pr(),"bad",True,"BLOCKED_DUPLICATE").startswith("BLOCKED_DUPLICATE_UNVERIFIED:"))
    def test_reject_non_draft(self):
        p=pr();p["draft"]=False
        self.assertTrue(decide(p,EXPECTED_DIFF,True,"BLOCKED_DUPLICATE").startswith("BLOCKED_DUPLICATE_UNVERIFIED:"))
    def test_no_existing(self):
        self.assertEqual(decide(None,None,False,"NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY"),"NO_EXISTING_DRAFT_REQUIRES_SEPARATE_APPROVAL")
    def test_unknown_state(self):
        self.assertEqual(decide(pr(),EXPECTED_DIFF,True,"BLOCKED_API_ERROR"),"BLOCKED_UNKNOWN_DUPLICATE_STATE")
if __name__=="__main__":unittest.main(verbosity=2)
