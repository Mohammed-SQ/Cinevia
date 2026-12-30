import sys,unittest
sys.path.insert(0,"automation-tests")
from target_run_attestation import inspect
def record():
    return dict(id=123,repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch="automation-controller",event="push",status="completed",conclusion="failure",run_attempt=2)
class Tests(unittest.TestCase):
    def test_valid_still_read_only(self):
        self.assertEqual(inspect(123,2,"mock",lambda path,token:record()),"ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE")
    def test_other_repo(self):
        r=record();r["repository"]={"full_name":"other/repo"}
        self.assertEqual(inspect(123,2,"mock",lambda p,t:r),"BLOCKED_WRONG_REPOSITORY_OR_RUN")
    def test_wrong_branch(self):
        r=record();r["head_branch"]="main"
        self.assertEqual(inspect(123,2,"mock",lambda p,t:r),"BLOCKED_UNTRUSTED_RUN_SOURCE")
    def test_success_run(self):
        r=record();r["conclusion"]="success"
        self.assertEqual(inspect(123,2,"mock",lambda p,t:r),"BLOCKED_NOT_FAILED")
    def test_wrong_attempt(self):
        self.assertEqual(inspect(123,1,"mock",lambda p,t:record()),"BLOCKED_ATTEMPT_MISMATCH")
    def test_missing_token(self):
        self.assertEqual(inspect(123,2,""),"BLOCKED_INVALID_TARGET")
    def test_api_failure(self):
        def fail(p,t):raise RuntimeError("unavailable")
        self.assertEqual(inspect(123,2,"mock",fail),"BLOCKED_API_ERROR")
    def test_unfinished_attempt(self):
        r=record()
        def fetch(path,token):
            if "/attempts/" in path:return {**r,"status":"in_progress"}
            return r
        self.assertEqual(inspect(123,2,"mock",fetch),"BLOCKED_ATTEMPT_NOT_FAILED")
if __name__=="__main__":unittest.main(verbosity=2)
