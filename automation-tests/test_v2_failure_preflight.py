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

from v2_failure_preflight import verify_live_v2
class LiveEvidenceTests(unittest.TestCase):
 def test_exact_run_step(self):
  import base64
  def api(path):
   if path.startswith("/actions/runs/") and "/jobs" in path:
    return {"total_count":1,"jobs":[{"name":"isolated-failure","conclusion":"failure","steps":[{"name":"Verify real sandbox arithmetic assertion","conclusion":"failure"}]}]}
   if path.startswith("/actions/runs/"):
    return dict(RUN,id=53219882817,run_attempt=1,head_sha="2df47ba6f785f6debec5f88b574b4bf6581115f9")
   return {"content":base64.b64encode(EXPECTED.encode()).decode()}
  self.assertEqual(verify_live_v2("mock",api),"V2_FAILED_ASSERTION_STEP_ATTESTED_READ_ONLY_NO_WRITE")

from target_run_attestation import assess_v2_fixture
class V2AttestationPolicyTests(unittest.TestCase):
 def setUp(self):
  self.run={"id":53219882817,"repository":{"full_name":"Mohammed-SQ/Cinevia"},"path":".github/workflows/self-healing-e2e-fixture-v2.yml","name":"CINEVIA Isolated E2E Fixture V2","head_branch":"automation-sandbox","event":"workflow_dispatch","status":"completed","conclusion":"failure","run_attempt":1,"head_sha":"2df47ba6f785f6debec5f88b574b4bf6581115f9"}
  self.attempt={"id":53219882817,"run_attempt":1,"status":"completed","conclusion":"failure"}
 def test_exact_v2_allowed_for_review(self):self.assertEqual(assess_v2_fixture(self.run,self.attempt,53219882817),"ATTESTED_V2_SANDBOX_FAILURE_REVIEW_ONLY_NO_WRITE")
 def test_different_sha_blocked(self):
  self.run["head_sha"]="0"*40
  self.assertEqual(assess_v2_fixture(self.run,self.attempt,53219882817),"BLOCKED_UNTRUSTED_V2_RUN")
