import sys,unittest
sys.path.insert(0,"automation-tests")
from existing_draft_handoff import assess,EXPECTED_DIFF
def pr():
    return dict(state="open",draft=True,merged=False,base="automation-sandbox",
        head="automation/self-healing-fixture-draft",
        head_repo_full_name="Mohammed-SQ/Cinevia",changed_files=1,commits=1)
class Tests(unittest.TestCase):
    def test_existing_draft(self):self.assertEqual(assess(pr(),EXPECTED_DIFF,True),"EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE")
    def test_not_draft(self):
        p=pr();p["draft"]=False
        self.assertEqual(assess(p,EXPECTED_DIFF,True),"BLOCKED_DRAFT_SCOPE")
    def test_wrong_base(self):
        p=pr();p["base"]="main"
        self.assertEqual(assess(p,EXPECTED_DIFF,True),"BLOCKED_DRAFT_SCOPE")
    def test_wrong_diff(self):self.assertEqual(assess(pr(),"other",True),"BLOCKED_UNVERIFIED_FIXTURE_DIFF")
    def test_missing_branch(self):self.assertEqual(assess(pr(),EXPECTED_DIFF,False),"BLOCKED_MISSING_DRAFT")
    def test_multiple_files(self):
        p=pr();p["changed_files"]=2
        self.assertEqual(assess(p,EXPECTED_DIFF,True),"BLOCKED_DRAFT_SCOPE")
if __name__=="__main__":unittest.main(verbosity=2)
