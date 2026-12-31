"""One combined end-to-end write-boundary contract.
The existing sandbox fixture must never generate a second Draft.
"""
import sys,unittest
sys.path.insert(0,"automation-tests")
from sandbox_draft_writer import create_draft,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,TARGET
from new_failure_e2e_gate import Evidence,decide
class Tests(unittest.TestCase):
    def test_approval_and_reservation_do_not_implicitly_authorize_writer(self):
        self.assertEqual(decide(Evidence(True,True,True,True,False,True)),
                         "ELIGIBLE_FOR_SEPARATELY_APPROVED_DRAFT_WRITER")
        self.assertEqual(create_draft("mock","RESERVATION_CREATED_NO_WRITE_AUTHORIZATION",
                         EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,TARGET),
                         "BLOCKED_WRITER_NOT_ENABLED")
    def test_unapproved_write_is_rejected(self):
        calls=[]
        def api(*args):
            calls.append(args)
            return {"draft":True,"base":{"ref":TARGET}}
        result=create_draft("mock","BLOCKED_ALREADY_RESERVED_OR_INVALID",
                            EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,TARGET,api=api)
        self.assertEqual(result,"BLOCKED_NO_ATOMIC_RESERVATION")
        self.assertEqual(calls,[])
    def test_duplicate_reuses_existing_without_new_write(self):
        self.assertEqual(decide(Evidence(True,True,True,True,True,True)),
                         "REUSE_EXISTING_DRAFT_NO_WRITE")
if __name__=="__main__":unittest.main(verbosity=2)
