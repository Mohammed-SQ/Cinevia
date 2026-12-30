import sys,unittest
sys.path.insert(0,"automation-tests")
from sandbox_draft_writer import create_draft,plan,HEAD,TARGET
from fixture_approval_gate import EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED
RESERVED="RESERVATION_CREATED_NO_WRITE_AUTHORIZATION"
def args():
    return ("mock",RESERVED,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,TARGET)
class Tests(unittest.TestCase):
    def test_not_enabled_without_adapter(self):
        self.assertEqual(create_draft(*args()),"BLOCKED_WRITER_NOT_ENABLED")
    def test_no_reservation(self):
        a=list(args());a[1]="BLOCKED_ALREADY_RESERVED_OR_INVALID"
        self.assertEqual(create_draft(*a),"BLOCKED_NO_ATOMIC_RESERVATION")
    def test_wrong_path(self):
        a=list(args());a[2]="src/index.js"
        self.assertEqual(create_draft(*a),"BLOCKED_UNAPPROVED_CHANGE")
    def test_wrong_base(self):
        a=list(args());a[-1]="main"
        self.assertEqual(create_draft(*a),"BLOCKED_UNAPPROVED_CHANGE")
    def test_wrong_patch(self):
        a=list(args());a[4]="malicious"
        self.assertEqual(create_draft(*a),"BLOCKED_UNAPPROVED_CHANGE")
    def test_missing_token(self):
        a=list(args());a[0]=""
        self.assertEqual(create_draft(*a),"BLOCKED_NO_TOKEN")
    def test_verified_draft(self):
        def fake(*a):return {"draft":True,"base":{"ref":TARGET}}
        self.assertEqual(create_draft(*args(),api=fake),"SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW")
    def test_non_draft_blocks(self):
        def fake(*a):return {"draft":False,"base":{"ref":TARGET}}
        self.assertEqual(create_draft(*args(),api=fake),"BLOCKED_UNVERIFIED_DRAFT")
    def test_error_blocks(self):
        def fail(*a):raise RuntimeError("offline")
        self.assertEqual(create_draft(*args(),api=fail),"BLOCKED_WRITER_ERROR")
if __name__=="__main__":unittest.main(verbosity=2)
