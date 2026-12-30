import sys,unittest
sys.path.insert(0,"automation-tests")
from approved_sandbox_handoff import inspect
GOOD="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE"
def run():
    return dict(id=123,repository={"full_name":"Mohammed-SQ/Cinevia"},
      head_branch="automation-sandbox",path=".github/workflows/self-healing-test.yml",
      name="CINEVIA Self-Healing Test",event="push",status="completed",
      conclusion="failure",run_attempt=1)
def fetch(path,token):
    return dict(run(),run_attempt=1) if "/attempts/" in path else run()
class Tests(unittest.TestCase):
    def test_handoff(self):
        self.assertEqual(inspect(123,1,"mock",fetch,lambda t:GOOD),"APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE")
    def test_wrong_attempt(self):
        self.assertEqual(inspect(123,2,"mock",fetch,lambda t:GOOD),"BLOCKED_ATTEMPT_MISMATCH")
    def test_wrong_draft(self):
        self.assertEqual(inspect(123,1,"mock",fetch,lambda t:"BLOCKED_DRAFT"),"BLOCKED_DRAFT:BLOCKED_DRAFT")
    def test_missing_token(self):
        self.assertEqual(inspect(123,1,"",fetch,lambda t:GOOD),"BLOCKED_INVALID_TARGET")
    def test_wrong_workflow(self):
        def wrong(path,token):
            x=fetch(path,token);x["path"]="other.yml";return x
        self.assertEqual(inspect(123,1,"mock",wrong,lambda t:GOOD),"BLOCKED_RUN:BLOCKED_UNTRUSTED_SANDBOX_WORKFLOW")
if __name__=="__main__":unittest.main(verbosity=2)
