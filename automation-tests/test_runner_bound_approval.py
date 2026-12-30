import sys,unittest
sys.path.insert(0,"automation-tests")
from runner_bound_approval import from_environment

def env():
    return dict(TARGET_RUN_ID="123",TARGET_ATTEMPT="1",
        APPROVAL_CONFIRMATION="CREATE_SANDBOX_DRAFT",
        RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
        RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
        RUNNER_REF="refs/heads/automation-controller",
        RUNNER_WORKFLOW_REF="Mohammed-SQ/Cinevia/.github/workflows/sandbox-concurrency-guard.yml@refs/heads/automation-controller")
class RunnerTests(unittest.TestCase):
    def test_valid(self):self.assertEqual(from_environment(env()),"TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE")
    def test_missing_confirmation(self):
        e=env();e.pop("APPROVAL_CONFIRMATION");self.assertEqual(from_environment(e),"BLOCKED_EXPLICIT_APPROVAL_REQUIRED")
    def test_other_actor(self):
        e=env();e["RUNNER_ACTOR"]="other";self.assertEqual(from_environment(e),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_other_triggering_actor(self):
        e=env();e["RUNNER_TRIGGERING_ACTOR"]="other";self.assertEqual(from_environment(e),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_ref(self):
        e=env();e["RUNNER_REF"]="refs/heads/main";self.assertEqual(from_environment(e),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_wrong_workflow(self):
        e=env();e["RUNNER_WORKFLOW_REF"]="other";self.assertEqual(from_environment(e),"BLOCKED_UNTRUSTED_DISPATCH_CONTEXT")
    def test_invalid_attempt(self):
        e=env();e["TARGET_ATTEMPT"]="0";self.assertEqual(from_environment(e),"BLOCKED_INVALID_TARGET")
    def test_invalid_run(self):
        e=env();e["TARGET_RUN_ID"]="1;bad";self.assertEqual(from_environment(e),"BLOCKED_INVALID_TARGET")
if __name__=="__main__":unittest.main(verbosity=2)
