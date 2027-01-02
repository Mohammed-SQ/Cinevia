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

class V2HandoffTests(unittest.TestCase):
    def test_v2_exact_id_required(self):
        calls=[]
        def fetch(path, token):
            calls.append(path)
            if path.endswith("/53219882817"):
                return {"id":53219882817,"run_attempt":1,"repository":{"full_name":"Mohammed-SQ/Cinevia"},"path":".github/workflows/self-healing-e2e-fixture-v2.yml","name":"CINEVIA Isolated E2E Fixture V2","head_branch":"automation-sandbox","event":"workflow_dispatch","status":"completed","conclusion":"failure","head_sha":"2df47ba6f785f6debec5f88b574b4bf6581115f9"}
            return {"id":53219882817,"run_attempt":1,"status":"completed","conclusion":"failure"}
        from approved_sandbox_handoff import inspect
        self.assertEqual(inspect(53219882817,1,"mock",fetch=fetch,draft_check=lambda token:"EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE",allow_v2=True),"APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE")
    def test_v2_rejects_other_run(self):
        from approved_sandbox_handoff import inspect
        self.assertEqual(inspect(49921217848,1,"mock",fetch=lambda p,t:{},draft_check=lambda t:"NO",allow_v2=True),"BLOCKED_RUN:BLOCKED_UNTRUSTED_V2_RUN")
