import sys, unittest
from unittest.mock import patch
sys.path.insert(0,"automation-tests")
from live_draft_readiness import evaluate_live
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH
class LiveTests(unittest.TestCase):
    def test_pr82_context_rejected_before_log_download(self):
        run={"run_attempt":1,"repository":{"full_name":"Mohammed-SQ/Cinevia"},
             "head_branch":"test/fixture-test-target-wiring","status":"completed",
             "conclusion":"failure","name":ALLOWED_WORKFLOW,"path":ALLOWED_WORKFLOW_PATH,
             "event":"pull_request"}
        jobs={"total_count":1,"jobs":[{"id":123,"conclusion":"failure"}]}
        with patch("live_draft_readiness.fetch_json",side_effect=[run,jobs]), patch("live_draft_readiness.fetch_job_log") as log:
            self.assertEqual(evaluate_live(52619140925,1,"token"),"BLOCKED_CI_CONTEXT")
            log.assert_not_called()
    def test_wrong_attempt(self):
        with patch("live_draft_readiness.fetch_json",return_value={"run_attempt":2}):
            self.assertEqual(evaluate_live(123,1,"token"),"BLOCKED_ATTEMPT")
    def test_invalid_run(self):
        self.assertEqual(evaluate_live(-1,1,"token"),"BLOCKED_INVALID_TARGET")
    def test_incomplete_jobs(self):
        with patch("live_draft_readiness.fetch_json",side_effect=[{"run_attempt":1},{"total_count":2,"jobs":[]}]):
            self.assertEqual(evaluate_live(123,1,"token"),"BLOCKED_INCOMPLETE_JOBS")
if __name__=="__main__":
    unittest.main(verbosity=2)
