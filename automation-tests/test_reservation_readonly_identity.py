import sys,unittest
sys.path.insert(0,"automation-tests")
from reservation_readonly_identity import verify,EXPECTED
from live_reservation_opt_in import run
def env():
    return dict(RESERVATION_CONFIRMATION="REVIEW_SANDBOX_RESERVATION",
      TARGET_RUN_ID="123",TARGET_ATTEMPT="1",GITHUB_SHA="a"*40,
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",RUNNER_WORKFLOW_REF=EXPECTED)
class Tests(unittest.TestCase):
    def test_valid_review_only(self):
        self.assertEqual(verify(env()),"RESERVATION_IDENTITY_REVIEW_ONLY_NO_WRITE")
        self.assertEqual(run(env()),"RESERVATION_REVIEW_ONLY_NO_WRITE")
    def test_other_workflow(self):
        e=env();e["RUNNER_WORKFLOW_REF"]=e["RUNNER_WORKFLOW_REF"]+"-evil"
        self.assertEqual(verify(e),"BLOCKED_RUNNER_CONTEXT")
    def test_other_actor(self):
        e=env();e["RUNNER_ACTOR"]="other"
        self.assertEqual(verify(e),"BLOCKED_RUNNER_CONTEXT")
    def test_wrong_branch(self):
        e=env();e["RUNNER_REF"]="refs/heads/main"
        self.assertEqual(verify(e),"BLOCKED_RUNNER_CONTEXT")
    def test_missing_confirmation(self):
        e=env();e["RESERVATION_CONFIRMATION"]=""
        self.assertEqual(verify(e),"BLOCKED_RESERVATION_CONFIRMATION")
    def test_bad_run(self):
        e=env();e["TARGET_RUN_ID"]="0"
        self.assertEqual(verify(e),"BLOCKED_INVALID_TARGET")
    def test_bad_attempt(self):
        e=env();e["TARGET_ATTEMPT"]="0"
        self.assertEqual(verify(e),"BLOCKED_INVALID_ATTEMPT")
    def test_bad_sha(self):
        e=env();e["GITHUB_SHA"]="bad"
        self.assertEqual(verify(e),"BLOCKED_SHA")
if __name__=="__main__":unittest.main(verbosity=2)
