import sys,unittest,urllib.error
from unittest.mock import patch
sys.path.insert(0,"automation-tests")
from live_remote_state import classify,inspect_remote
from live_pr_dedup import REPO,BASE,HEAD
def pr(state="closed",head=HEAD,base=BASE):
    return {"state":state,"head":{"ref":head,"repo":{"full_name":REPO}},"base":{"ref":base}}
class RemoteTests(unittest.TestCase):
    def test_empty_review_only(self):
        self.assertEqual(classify({"exists":False},[]),"REMOTE_STATE_REVIEW_ONLY_NO_WRITE")
    def test_existing_branch(self):
        self.assertEqual(classify({"exists":True},[]),"BLOCKED_BRANCH_PRESENT_OR_UNKNOWN")
    def test_unknown_branch(self):
        self.assertEqual(classify({},[]),"BLOCKED_BRANCH_PRESENT_OR_UNKNOWN")
    def test_closed_proposal(self):
        self.assertEqual(classify({"exists":False},[pr()]),"BLOCKED_EXISTING_PROPOSAL")
    def test_open_proposal(self):
        self.assertEqual(classify({"exists":False},[pr("open")]),"BLOCKED_EXISTING_PROPOSAL")
    def test_unrelated(self):
        self.assertEqual(classify({"exists":False},[pr(head="other")]),"REMOTE_STATE_REVIEW_ONLY_NO_WRITE")
    def test_malformed(self):
        self.assertEqual(classify({"exists":False},[{"head":None,"base":None}]),"BLOCKED_PR_METADATA")
    def test_full_page(self):
        self.assertEqual(classify({"exists":False},[pr(head="other")]*100),"BLOCKED_PR_LIST_INCOMPLETE")
    def test_non404_branch_error(self):
        error=urllib.error.HTTPError("url",403,"forbidden",{},None)
        with patch("live_remote_state.fetch_json",side_effect=error):
            self.assertEqual(inspect_remote("token"),"BLOCKED_BRANCH_QUERY")
    def test_404_then_empty(self):
        error=urllib.error.HTTPError("url",404,"not found",{},None)
        with patch("live_remote_state.fetch_json",side_effect=[error,[]]):
            self.assertEqual(inspect_remote("token"),"REMOTE_STATE_REVIEW_ONLY_NO_WRITE")
if __name__=="__main__":unittest.main(verbosity=2)
