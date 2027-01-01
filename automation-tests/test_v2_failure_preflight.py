import sys,unittest,base64
sys.path.insert(0,"automation-tests")
from v2_failure_preflight import verify,EXPECTED
RUN={"repository":{"full_name":"Mohammed-SQ/Cinevia"},
"path":".github/workflows/self-healing-e2e-fixture-v2.yml",
"name":"CINEVIA Isolated E2E Fixture V2","head_branch":"automation-sandbox",
"event":"workflow_dispatch","status":"completed","conclusion":"failure","head_sha":"a"*40}
class Tests(unittest.TestCase):
 def test_missing_fixture_blocks(self):self.assertEqual(verify(RUN,None),"BLOCKED_MISSING_FIXTURE_AT_FAILED_SHA")
 def test_correct_fixture_requires_logs(self):
  self.assertEqual(verify(RUN,{"content":base64.b64encode(EXPECTED.encode()).decode()}),"FIXTURE_PRESENT_BUT_FAILURE_REASON_STILL_REQUIRES_LOG_VERIFICATION")
 def test_wrong_branch_blocks(self):self.assertEqual(verify(dict(RUN,head_branch="samsung-remote-fix"),{}),"BLOCKED_RUN")
 def test_wrong_fixture_blocks(self):self.assertEqual(verify(RUN,{"content":base64.b64encode(b"wrong").decode()}),"BLOCKED_WRONG_FIXTURE")
if __name__=="__main__":unittest.main(verbosity=2)
