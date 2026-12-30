import sys,unittest
sys.path.insert(0,"automation-tests")
from live_reservation_opt_in import run
from reservation_readonly_identity import EXPECTED
def env():
    return dict(RESERVATION_CONFIRMATION="REVIEW_SANDBOX_RESERVATION",
      TARGET_RUN_ID="123",TARGET_ATTEMPT="2",GITHUB_SHA="a"*40,GH_TOKEN="mock",
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",RUNNER_WORKFLOW_REF=EXPECTED)
OK="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE"
REMOTE="ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE"
class Tests(unittest.TestCase):
    def test_valid_remains_read_only(self):
        self.assertEqual(run(env(),lambda *a:OK,lambda *a:REMOTE),"RESERVATION_REVIEW_ONLY_NO_WRITE")
    def test_exact_attempt_forwarded(self):
        def check(run,attempt,approved_run,approved_attempt,approved,token):
            self.assertEqual((run,attempt,approved_run,approved_attempt,approved),(123,2,123,2,True))
            return REMOTE
        self.assertEqual(run(env(),lambda *a:OK,check),"RESERVATION_REVIEW_ONLY_NO_WRITE")
    def test_failed_attestation_blocks_remote(self):
        def forbidden(*a):raise AssertionError("remote must not run")
        self.assertEqual(run(env(),lambda *a:"BLOCKED_NOT_FAILED",forbidden),"BLOCKED_ATTESTATION:BLOCKED_NOT_FAILED")
    def test_duplicate_blocks(self):
        self.assertEqual(run(env(),lambda *a:OK,lambda *a:"BLOCKED_REMOTE_STATE:EXISTS"),"BLOCKED_REMOTE_REVIEW:BLOCKED_REMOTE_STATE:EXISTS")
    def test_missing_token(self):
        e=env();e["GH_TOKEN"]=""
        self.assertEqual(run(e),"BLOCKED_MISSING_TOKEN")
    def test_wrong_identity_blocks_before_api(self):
        e=env();e["RUNNER_ACTOR"]="other"
        self.assertEqual(run(e),"BLOCKED_RUNNER_CONTEXT")
    def test_api_exception_blocks(self):
        def fail(*a):raise RuntimeError("offline")
        self.assertEqual(run(env(),fail,lambda *a:REMOTE),"BLOCKED_LIVE_API_ERROR")
if __name__=="__main__":unittest.main(verbosity=2)
