import sys,unittest
sys.path.insert(0,"automation-tests")
from reservation_bridge import evaluate
def env():
    return {"TARGET_RUN_ID":"123","TARGET_ATTEMPT":"1","GITHUB_SHA":"a"*40}
OK=lambda _: "LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE"
class Tests(unittest.TestCase):
    def test_success_is_only_plan(self):
        self.assertEqual(evaluate(env(),OK),"RESERVATION_PLAN_REVIEW_ONLY_NO_WRITE:refs/heads/automation-approval-used/123-1")
    def test_prewrite_denied(self):
        self.assertEqual(evaluate(env(),lambda _:"BLOCKED_EVIDENCE"),"BLOCKED_PREWRITE:BLOCKED_EVIDENCE")
    def test_bad_run(self):
        e=env();e["TARGET_RUN_ID"]="0"
        self.assertEqual(evaluate(e,OK),"BLOCKED_INVALID_RESERVATION_TARGET")
    def test_bad_attempt(self):
        e=env();e["TARGET_ATTEMPT"]="2;bad"
        self.assertEqual(evaluate(e,OK),"BLOCKED_INVALID_RESERVATION_TARGET")
    def test_bad_sha(self):
        e=env();e["GITHUB_SHA"]="invalid"
        self.assertEqual(evaluate(e,OK),"BLOCKED_INVALID_COMMIT")
    def test_no_network_if_prewrite_blocked(self):
        self.assertEqual(evaluate({},lambda _:"BLOCKED_DISPATCH"),"BLOCKED_PREWRITE:BLOCKED_DISPATCH")
if __name__=="__main__":unittest.main(verbosity=2)
