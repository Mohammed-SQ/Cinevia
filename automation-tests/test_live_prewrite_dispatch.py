import sys,unittest
sys.path.insert(0,"automation-tests")
from live_prewrite_dispatch import execute
def env():
    return dict(TARGET_RUN_ID="123",TARGET_ATTEMPT="1",
        APPROVAL_CONFIRMATION="CREATE_SANDBOX_DRAFT",GH_TOKEN="mock-token",
        RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
        RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
        RUNNER_REF="refs/heads/automation-controller",
        RUNNER_WORKFLOW_REF="Mohammed-SQ/Cinevia/.github/workflows/sandbox-concurrency-guard.yml@refs/heads/automation-controller")
class LiveTests(unittest.TestCase):
    def test_valid_still_no_write(self):
        self.assertEqual(execute(env(),lambda *a:"ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE"),"LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE")
    def test_bad_actor_never_fetches(self):
        e=env();e["RUNNER_ACTOR"]="other"
        def forbidden(*a):raise AssertionError("must not fetch")
        self.assertEqual(execute(e,forbidden),"BLOCKED_DISPATCH:BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_missing_confirmation(self):
        e=env();e["APPROVAL_CONFIRMATION"]=""
        self.assertEqual(execute(e),"BLOCKED_DISPATCH:BLOCKED_EXPLICIT_APPROVAL_REQUIRED")
    def test_duplicate_blocks(self):
        self.assertEqual(execute(env(),lambda *a:"BLOCKED_REMOTE_STATE:BLOCKED_EXISTING_PROPOSAL"),"BLOCKED_REVIEW:BLOCKED_REMOTE_STATE:BLOCKED_EXISTING_PROPOSAL")
    def test_wrong_attempt_blocks(self):
        self.assertEqual(execute(env(),lambda *a:"BLOCKED_LIVE_EVIDENCE:BLOCKED_ATTEMPT"),"BLOCKED_REVIEW:BLOCKED_LIVE_EVIDENCE:BLOCKED_ATTEMPT")
    def test_missing_token(self):
        e=env();e["GH_TOKEN"]=""
        self.assertEqual(execute(e),"BLOCKED_MISSING_TOKEN")
    def test_fetch_failure_blocks(self):
        def broken(*a):raise RuntimeError("network failure")
        self.assertEqual(execute(env(),broken),"BLOCKED_LIVE_CHECK_ERROR")
if __name__=="__main__":unittest.main(verbosity=2)
