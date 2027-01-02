import sys,unittest
sys.path.insert(0,"automation-tests")
from v2_failure_preflight import verify_live_v2
class V2FailureRunTests(unittest.TestCase):
 def test_reject_other_run(self):
  def wrong(p):return {}
  self.assertEqual(verify_live_v2("mock",wrong),"BLOCKED_WRONG_RUN")
 def test_no_token(self):self.assertEqual(verify_live_v2(""),"BLOCKED_TOKEN")
