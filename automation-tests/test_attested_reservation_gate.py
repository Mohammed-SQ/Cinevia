import sys,unittest
sys.path.insert(0,"automation-tests")
from attested_reservation_gate import evaluate
from reservation_readonly_identity import EXPECTED
def env():
    return dict(RESERVATION_CONFIRMATION="REVIEW_SANDBOX_RESERVATION",
      TARGET_RUN_ID="123",TARGET_ATTEMPT="1",GITHUB_SHA="a"*40,GH_TOKEN="mock",
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",RUNNER_WORKFLOW_REF=EXPECTED)
GOOD="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE"
PLAN="RESERVATION_PLAN_REVIEW_ONLY_NO_WRITE:refs/heads/automation-approval-used/123-1"
class Tests(unittest.TestCase):
    def test_review_only(self):
        self.assertEqual(evaluate(env(),lambda *a:GOOD,lambda e:PLAN),"ATTESTED_RESERVATION_REVIEW_ONLY_NO_WRITE")
    def test_wrong_actor(self):
        e=env();e["RUNNER_ACTOR"]="other"
        self.assertEqual(evaluate(e,lambda *a:GOOD,lambda e:PLAN),"BLOCKED_IDENTITY")
    def test_missing_token(self):
        e=env();e["GH_TOKEN"]=""
        self.assertEqual(evaluate(e),"BLOCKED_TOKEN")
    def test_wrong_attempt_evidence(self):
        self.assertEqual(evaluate(env(),lambda *a:"BLOCKED_ATTEMPT_MISMATCH",lambda e:PLAN),"BLOCKED_ATTESTATION:BLOCKED_ATTEMPT_MISMATCH")
    def test_not_failed(self):
        self.assertEqual(evaluate(env(),lambda *a:"BLOCKED_NOT_FAILED",lambda e:PLAN),"BLOCKED_ATTESTATION:BLOCKED_NOT_FAILED")
    def test_api_failure(self):
        def broken(*a):raise OSError("offline")
        self.assertEqual(evaluate(env(),broken,lambda e:PLAN),"BLOCKED_ATTESTATION_ERROR")
    def test_preview_blocked(self):
        self.assertEqual(evaluate(env(),lambda *a:GOOD,lambda e:"BLOCKED_PREWRITE"),"BLOCKED_READINESS:BLOCKED_PREWRITE")
    def test_no_write_api(self):
        self.assertEqual(evaluate(env(),lambda *a:GOOD,lambda e:PLAN),"ATTESTED_RESERVATION_REVIEW_ONLY_NO_WRITE")
if __name__=="__main__":unittest.main(verbosity=2)
