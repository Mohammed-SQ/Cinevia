import sys,unittest
sys.path.insert(0,"automation-tests")
from target_run_attestation import assess_sandbox_fixture
def run():
    return dict(id=123,repository={"full_name":"Mohammed-SQ/Cinevia"},
      head_branch="automation-sandbox",path=".github/workflows/self-healing-test.yml",
      name="CINEVIA Self-Healing Test",event="push",status="completed",
      conclusion="failure",run_attempt=1)
def attempt():return dict(id=123,run_attempt=1,status="completed",conclusion="failure")
class Tests(unittest.TestCase):
    def test_exact_sandbox_failure(self):
        self.assertEqual(assess_sandbox_fixture(run(),attempt(),123),"ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE")
    def test_wrong_workflow(self):
        r=run();r["path"]=".github/workflows/other.yml"
        self.assertEqual(assess_sandbox_fixture(r,attempt(),123),"BLOCKED_UNTRUSTED_SANDBOX_WORKFLOW")
    def test_wrong_branch(self):
        r=run();r["head_branch"]="main"
        self.assertEqual(assess_sandbox_fixture(r,attempt(),123),"BLOCKED_UNTRUSTED_SANDBOX_WORKFLOW")
    def test_success_is_not_failure(self):
        r=run();r["conclusion"]="success"
        self.assertEqual(assess_sandbox_fixture(r,attempt(),123),"BLOCKED_NOT_FAILED")
if __name__=="__main__":unittest.main(verbosity=2)
