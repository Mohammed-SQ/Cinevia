import sys,unittest
sys.path.insert(0,"automation-tests")
from v2_reservation_readiness import inspect,RUN_ID,ATTEMPT,SHA
from atomic_replay_reservation import reservation_ref
EVIDENCE="V2_ATTESTED_REVIEW_ONLY_WRITER_NOT_AUTHORIZED"
class Tests(unittest.TestCase):
    def test_absent_marker_is_not_write_authorization(self):
        def lookup(ref,sha,token):
            self.assertEqual(ref,reservation_ref(RUN_ID,ATTEMPT))
            self.assertEqual(sha,SHA)
            return "ABSENT"
        self.assertEqual(inspect("mock",EVIDENCE,lookup),"V2_MARKER_ABSENT_REVIEW_ONLY_NO_WRITE")
    def test_existing_marker_is_not_write_authorization(self):
        self.assertEqual(inspect("mock",EVIDENCE,lambda *args:"EXISTS_MATCHING"),"V2_MARKER_EXISTS_REVIEW_ONLY_NO_WRITE")
    def test_bad_evidence_never_looks_up(self):
        def forbidden(*args):raise AssertionError("should not query")
        self.assertEqual(inspect("mock","BLOCKED",forbidden),"BLOCKED_V2_EVIDENCE")
    def test_unknown_remote_state_fails_closed(self):
        self.assertEqual(inspect("mock",EVIDENCE,lambda *args:"BLOCKED_MISMATCH"),"BLOCKED_RESERVATION_STATE")
    def test_missing_token_fails_closed(self):
        self.assertEqual(inspect("",EVIDENCE,lambda *args:"ABSENT"),"BLOCKED_TOKEN")
if __name__=="__main__":unittest.main(verbosity=2)
