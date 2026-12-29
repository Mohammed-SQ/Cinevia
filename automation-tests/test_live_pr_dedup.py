import sys, unittest
from unittest.mock import patch
sys.path.insert(0,"automation-tests")
from live_pr_dedup import classify_pulls,check_open_proposals,REPO,HEAD,BASE

def pr(head=HEAD,base=BASE,repo=REPO):
    return {"head":{"ref":head,"repo":{"full_name":repo}},"base":{"ref":base}}
class DedupTests(unittest.TestCase):
    def test_existing_fixture(self):
        self.assertEqual(classify_pulls([pr()],1),"BLOCKED_DUPLICATE")
    def test_unrelated_head(self):
        self.assertEqual(classify_pulls([pr(head="other")],1),"NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY")
    def test_other_repo(self):
        self.assertEqual(classify_pulls([pr(repo="elsewhere/fork")],1),"NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY")
    def test_other_base(self):
        self.assertEqual(classify_pulls([pr(base="other")],1),"NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY")
    def test_incomplete(self):
        self.assertEqual(classify_pulls([],1),"BLOCKED_INCOMPLETE_PR_LIST")
    def test_malformed(self):
        self.assertEqual(classify_pulls([{"head":None,"base":None}],1),"BLOCKED_INVALID_PR_METADATA")
    def test_full_page_blocks(self):
        with patch("live_pr_dedup.fetch_json",return_value=[pr(head="other")]*100):
            self.assertEqual(check_open_proposals("token"),"BLOCKED_INCOMPLETE_PR_LIST")
    def test_live_empty_readonly(self):
        with patch("live_pr_dedup.fetch_json",return_value=[]) as fetch:
            self.assertEqual(check_open_proposals("token"),"NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY")
            self.assertEqual(fetch.call_count,1)
if __name__=="__main__":
    unittest.main(verbosity=2)
