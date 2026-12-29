import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, "automation-tests")
from live_draft_readiness import evaluate_live
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def run():
    return {"run_attempt":1,"repository":{"full_name":"Mohammed-SQ/Cinevia"},
            "head_branch":"automation-sandbox","status":"completed",
            "conclusion":"failure","name":ALLOWED_WORKFLOW,
            "path":ALLOWED_WORKFLOW_PATH,"event":"workflow_dispatch"}
def jobs():
    return {"total_count":1,"jobs":[{"id":123,"name":"repair-test",
            "status":"completed","conclusion":"failure",
            "steps":[{"name":"Run self-healing test","conclusion":"failure"}]}]}
LOG="2026-12-29T22:15:30.1234567Z AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"
class BridgeTests(unittest.TestCase):
    def test_duplicate_blocks_before_log(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[run(),jobs()]), \
             patch("live_draft_readiness.check_open_proposals",return_value="BLOCKED_DUPLICATE"), \
             patch("live_draft_readiness.fetch_job_log") as log:
            self.assertEqual(evaluate_live(123,1,"token",True),"BLOCKED_PR_DEDUP:BLOCKED_DUPLICATE")
            log.assert_not_called()
    def test_incomplete_pr_list_blocks(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[run(),jobs()]), \
             patch("live_draft_readiness.check_open_proposals",return_value="BLOCKED_INCOMPLETE_PR_LIST"), \
             patch("live_draft_readiness.fetch_job_log") as log:
            self.assertEqual(evaluate_live(123,1,"token",True),"BLOCKED_PR_DEDUP:BLOCKED_INCOMPLETE_PR_LIST")
            log.assert_not_called()
    def test_valid_fixture_still_requires_approval(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[run(),jobs()]), \
             patch("live_draft_readiness.check_open_proposals",return_value="NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY"), \
             patch("live_draft_readiness.fetch_job_log",return_value=LOG):
            self.assertIn("BLOCKED_APPROVAL",evaluate_live(123,1,"token",False))
    def test_approved_fixture_only_review(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[run(),jobs()]), \
             patch("live_draft_readiness.check_open_proposals",return_value="NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY"), \
             patch("live_draft_readiness.fetch_job_log",return_value=LOG):
            self.assertEqual(evaluate_live(123,1,"token",True),"DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE")
    def test_unknown_evidence_blocked(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[run(),jobs()]), \
             patch("live_draft_readiness.check_open_proposals",return_value="NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY"), \
             patch("live_draft_readiness.fetch_job_log",return_value="unrelated"):
            self.assertIn("BLOCKED_EVIDENCE",evaluate_live(123,1,"token",True))
if __name__=="__main__":
    unittest.main(verbosity=2)
