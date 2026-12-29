import sys,unittest
from unittest.mock import patch
sys.path.insert(0,"automation-tests")
from attempt_bound_remote_review import review
READY="DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE"
REMOTE="REMOTE_STATE_REVIEW_ONLY_NO_WRITE"
class ReviewTests(unittest.TestCase):
    def test_approved_still_no_write(self):
        with patch("attempt_bound_remote_review.evaluate_live",return_value=READY),patch("attempt_bound_remote_review.inspect_remote",return_value=REMOTE):
            self.assertEqual(review(123,1,123,1,True,"token"),"ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE")
    def test_wrong_run(self):
        with patch("attempt_bound_remote_review.evaluate_live") as e:
            self.assertEqual(review(123,1,124,1,True,"token"),"BLOCKED_EXPLICIT_ATTEMPT_APPROVAL")
            e.assert_not_called()
    def test_wrong_attempt(self):
        self.assertEqual(review(123,1,123,2,True,"token"),"BLOCKED_EXPLICIT_ATTEMPT_APPROVAL")
    def test_missing_approval(self):
        self.assertEqual(review(123,1,123,1,False,"token"),"BLOCKED_EXPLICIT_ATTEMPT_APPROVAL")
    def test_invalid_target(self):
        self.assertEqual(review(0,1,0,1,True,"token"),"BLOCKED_TARGET")
    def test_evidence_blocked_before_remote(self):
        with patch("attempt_bound_remote_review.evaluate_live",return_value="BLOCKED_CI_CONTEXT"),patch("attempt_bound_remote_review.inspect_remote") as remote:
            self.assertEqual(review(123,1,123,1,True,"token"),"BLOCKED_LIVE_EVIDENCE:BLOCKED_CI_CONTEXT")
            remote.assert_not_called()
    def test_existing_branch(self):
        with patch("attempt_bound_remote_review.evaluate_live",return_value=READY),patch("attempt_bound_remote_review.inspect_remote",return_value="BLOCKED_BRANCH_PRESENT_OR_UNKNOWN"):
            self.assertEqual(review(123,1,123,1,True,"token"),"BLOCKED_REMOTE_STATE:BLOCKED_BRANCH_PRESENT_OR_UNKNOWN")
    def test_existing_closed_pr(self):
        with patch("attempt_bound_remote_review.evaluate_live",return_value=READY),patch("attempt_bound_remote_review.inspect_remote",return_value="BLOCKED_EXISTING_PROPOSAL"):
            self.assertEqual(review(123,1,123,1,True,"token"),"BLOCKED_REMOTE_STATE:BLOCKED_EXISTING_PROPOSAL")
    def test_remote_api_failure(self):
        with patch("attempt_bound_remote_review.evaluate_live",return_value=READY),patch("attempt_bound_remote_review.inspect_remote",return_value="BLOCKED_PR_QUERY"):
            self.assertEqual(review(123,1,123,1,True,"token"),"BLOCKED_REMOTE_STATE:BLOCKED_PR_QUERY")
if __name__=="__main__": unittest.main(verbosity=2)
