import sys,unittest
sys.path.insert(0,"automation-tests")
from live_reservation_opt_in import run
def env():
    return dict(RESERVATION_CONFIRMATION="REVIEW_SANDBOX_RESERVATION",
      TARGET_RUN_ID="123",TARGET_ATTEMPT="1",GITHUB_SHA="a"*40,
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",
      RUNNER_WORKFLOW_REF="Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller")
class Tests(unittest.TestCase):
    def test_shared_policy_blocks_no_write(self):
        self.assertEqual(run(env()),"RESERVATION_REVIEW_ONLY_NO_WRITE")
    def test_requires_confirmation(self):
        e=env();e["RESERVATION_CONFIRMATION"]=""
        self.assertEqual(run(e),"BLOCKED_RESERVATION_CONFIRMATION")
    def test_wrong_actor(self):
        e=env();e["RUNNER_ACTOR"]="other"
        self.assertEqual(run(e),"BLOCKED_RUNNER_CONTEXT")
    def test_wrong_workflow(self):
        e=env();e["RUNNER_WORKFLOW_REF"]="other"
        self.assertEqual(run(e),"BLOCKED_RUNNER_CONTEXT")
    def test_invalid_run(self):
        e=env();e["TARGET_RUN_ID"]="0"
        self.assertEqual(run(e),"BLOCKED_INVALID_TARGET")
    def test_invalid_attempt(self):
        e=env();e["TARGET_ATTEMPT"]="0"
        self.assertEqual(run(e),"BLOCKED_INVALID_ATTEMPT")
    def test_bad_sha(self):
        e=env();e["GITHUB_SHA"]="bad"
        self.assertEqual(run(e),"BLOCKED_SHA")
if __name__=="__main__":unittest.main(verbosity=2)
