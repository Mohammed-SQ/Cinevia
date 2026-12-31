import sys,unittest
sys.path.insert(0,"automation-tests")
from final_sandbox_orchestrator import execute
OK="APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE"
DRAFT="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE"
SHA="a"*40
def goodrun(*args):return {"head_sha":SHA}
class Tests(unittest.TestCase):
    def run_case(self,handoff=OK,marker="EXISTS_MATCHING",draft=DRAFT):
        return execute("mock",lambda *a:handoff,goodrun,lambda *a:marker,lambda *a:draft)
    def test_verified_reuse(self):
        self.assertEqual(self.run_case(),"EXISTING_SANDBOX_DRAFT_REUSED_AFTER_VERIFIED_APPROVAL_AND_ATOMIC_MARKER_NO_WRITE")
    def test_approval_rejected(self):
        self.assertEqual(self.run_case(handoff="BLOCKED"),"BLOCKED_HANDOFF")
    def test_marker_missing(self):
        self.assertEqual(self.run_case(marker="ABSENT"),"BLOCKED_ATOMIC_MARKER_ABSENT")
    def test_draft_invalid(self):
        self.assertEqual(self.run_case(draft="BLOCKED"),"BLOCKED_EXISTING_DRAFT")
    def test_missing_token(self):
        self.assertEqual(execute(""),"BLOCKED_MISSING_TOKEN")
    def test_api_failure(self):
        def broken(*args):raise RuntimeError()
        self.assertEqual(execute("mock",lambda *a:OK,broken),"BLOCKED_REMOTE_STATE")
if __name__=="__main__":unittest.main(verbosity=2)
