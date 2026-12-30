import sys,unittest
sys.path.insert(0,"automation-tests")
from self_healing_end_to_end import decide
from reservation_readonly_identity import EXPECTED
GOOD="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE"
REMOTE="ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE"
def env():
    return dict(RESERVATION_CONFIRMATION="REVIEW_SANDBOX_RESERVATION",
      TARGET_RUN_ID="123",TARGET_ATTEMPT="2",GITHUB_SHA="a"*40,GH_TOKEN="mock",
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",RUNNER_WORKFLOW_REF=EXPECTED)
class Tests(unittest.TestCase):
    def test_preview_only(self):
        self.assertEqual(decide(env(),lambda *a:GOOD,lambda *a:REMOTE,set()),"DRAFT_PROPOSAL_PREVIEW_ONLY_NO_WRITE")
    def test_replay(self):
        refs={"refs/heads/automation-approval-used/123-2"}
        self.assertEqual(decide(env(),lambda *a:GOOD,lambda *a:REMOTE,refs),"BLOCKED_REPLAY")
    def test_unknown_remote(self):
        self.assertEqual(decide(env(),lambda *a:GOOD,lambda *a:REMOTE,None),"BLOCKED_UNKNOWN_REMOTE_STATE")
    def test_failure_not_authorized(self):
        self.assertEqual(decide(env(),lambda *a:"BLOCKED_NOT_FAILED",lambda *a:REMOTE,set()),"BLOCKED_REVIEW:BLOCKED_ATTESTATION:BLOCKED_NOT_FAILED")
    def test_approval_missing(self):
        e=env();e["RESERVATION_CONFIRMATION"]=""
        self.assertEqual(decide(e,lambda *a:GOOD,lambda *a:REMOTE,set()),"BLOCKED_REVIEW:BLOCKED_RESERVATION_CONFIRMATION")
    def test_remote_reject(self):
        self.assertEqual(decide(env(),lambda *a:GOOD,lambda *a:"BLOCKED_EXISTING_PR",set()),"BLOCKED_REVIEW:BLOCKED_REMOTE_REVIEW:BLOCKED_EXISTING_PR")
if __name__=="__main__":unittest.main(verbosity=2)
