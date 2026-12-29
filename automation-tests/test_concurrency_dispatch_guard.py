import sys,unittest
sys.path.insert(0,"automation-tests")
from concurrency_dispatch_guard import check
def valid(run="123",attempt="1",repo="Mohammed-SQ/Cinevia",actor="Mohammed-SQ",ref="refs/heads/automation-controller",event="workflow_dispatch"):
    return check(run,attempt,repo,actor,ref,event)
class GuardTests(unittest.TestCase):
    def test_valid_is_read_only(self): self.assertEqual(valid(),"CONCURRENCY_GUARD_READ_ONLY")
    def test_zero_run(self): self.assertEqual(valid(run="0"),"BLOCKED_TARGET")
    def test_bad_run(self): self.assertEqual(valid(run="1;echo bad"),"BLOCKED_TARGET")
    def test_zero_attempt(self): self.assertEqual(valid(attempt="0"),"BLOCKED_ATTEMPT")
    def test_wrong_actor(self): self.assertEqual(valid(actor="other"),"BLOCKED_CONTEXT")
    def test_wrong_repo(self): self.assertEqual(valid(repo="other/repo"),"BLOCKED_CONTEXT")
    def test_wrong_ref(self): self.assertEqual(valid(ref="refs/heads/main"),"BLOCKED_CONTEXT")
    def test_wrong_event(self): self.assertEqual(valid(event="pull_request"),"BLOCKED_CONTEXT")
if __name__=="__main__": unittest.main(verbosity=2)
