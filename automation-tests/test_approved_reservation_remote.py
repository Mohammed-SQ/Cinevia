import sys,unittest,urllib.error
sys.path.insert(0,"automation-tests")
from approved_reservation_remote import inspect
REF="refs/heads/automation-approval-used/49921217848-1"
def missing(path,token):
    raise urllib.error.HTTPError("https://api.github.com",404,"Not Found",{},None)
class Tests(unittest.TestCase):
    def test_absent(self):
        self.assertEqual(inspect(49921217848,1,"mock",missing),"RESERVATION_REF_ABSENT_READ_ONLY")
    def test_present(self):
        self.assertEqual(inspect(49921217848,1,"mock",lambda p,t:{"ref":REF,"object":{"type":"commit"}}),"RESERVATION_REF_PRESENT_READ_ONLY")
    def test_wrong_ref(self):
        self.assertEqual(inspect(49921217848,1,"mock",lambda p,t:{"ref":"refs/heads/main","object":{"type":"commit"}}),"BLOCKED_AMBIGUOUS_RESERVATION_REF")
    def test_auth_failure(self):
        def forbidden(p,t):raise urllib.error.HTTPError("url",403,"Forbidden",{},None)
        self.assertEqual(inspect(49921217848,1,"mock",forbidden),"BLOCKED_RESERVATION_LOOKUP")
    def test_missing_token(self):
        self.assertEqual(inspect(49921217848,1,"",missing),"BLOCKED_MISSING_TOKEN")
    def test_invalid_id(self):
        self.assertEqual(inspect(0,1,"mock",missing),"BLOCKED_INVALID_TARGET")
if __name__=="__main__":unittest.main(verbosity=2)
