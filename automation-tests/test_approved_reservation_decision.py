import sys,unittest
sys.path.insert(0,"automation-tests")
from approved_reservation_decision import decide
OK="APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE"
class Tests(unittest.TestCase):
    def test_existing_draft_reuse(self):
        self.assertEqual(decide(OK,49921217848,1,False),"EXISTING_DRAFT_REUSED_RESERVATION_NOT_NEEDED_NO_WRITE")
    def test_existing_reservation(self):
        self.assertEqual(decide(OK,49921217848,1,"refs/heads/automation-approval-used/49921217848-1"),"BLOCKED_ALREADY_RESERVED")
    def test_unverified_approval(self):
        self.assertEqual(decide("BLOCKED_RUN",49921217848,1,False),"BLOCKED_UNVERIFIED_APPROVAL")
    def test_unknown_remote(self):
        self.assertEqual(decide(OK,49921217848,1,None),"BLOCKED_UNKNOWN_REMOTE_RESERVATION_STATE")
    def test_invalid_attempt(self):
        self.assertEqual(decide(OK,49921217848,0,False),"BLOCKED_INVALID_TARGET")
if __name__=="__main__":unittest.main(verbosity=2)
