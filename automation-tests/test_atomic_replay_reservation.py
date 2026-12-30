import io,json,sys,unittest,urllib.error
sys.path.insert(0,"automation-tests")
from atomic_replay_reservation import reserve,reservation_ref
SHA="a"*40
class Response:
    status=201
    def __init__(self,data): self.data=io.BytesIO(json.dumps(data).encode())
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,*args): return self.data.read(*args)
class Tests(unittest.TestCase):
    def test_ref_is_attempt_specific(self):
        self.assertNotEqual(reservation_ref(12,1),reservation_ref(12,2))
    def test_unverified_cannot_write(self):
        def forbidden(*args,**kwargs):raise AssertionError("network must not be used")
        self.assertEqual(reserve(12,1,SHA,"token",opener=forbidden),"BLOCKED_UNVERIFIED_CONTEXT")
    def test_valid_atomic_create(self):
        def mock(req,timeout):
            self.assertEqual(req.get_method(),"POST")
            self.assertEqual(json.loads(req.data)["ref"],reservation_ref(12,1))
            return Response({"ref":reservation_ref(12,1)})
        self.assertEqual(reserve(12,1,SHA,"token",verified=True,opener=mock),"RESERVATION_CREATED_NO_WRITE_AUTHORIZATION")
    def test_duplicate_blocks(self):
        def duplicate(req,timeout):
            raise urllib.error.HTTPError(req.full_url,422,"exists",{},None)
        self.assertEqual(reserve(12,1,SHA,"token",verified=True,opener=duplicate),"BLOCKED_ALREADY_RESERVED_OR_INVALID")
    def test_forbidden_blocks(self):
        def forbidden(req,timeout):
            raise urllib.error.HTTPError(req.full_url,403,"forbidden",{},None)
        self.assertEqual(reserve(12,1,SHA,"token",verified=True,opener=forbidden),"BLOCKED_RESERVATION_API_ERROR")
    def test_invalid_sha(self):
        self.assertEqual(reserve(12,1,"bad","token",verified=True),"BLOCKED_INVALID_SHA")
    def test_invalid_target(self):
        self.assertEqual(reserve(0,1,SHA,"token",verified=True),"BLOCKED_INVALID_TARGET")
    def test_missing_token(self):
        self.assertEqual(reserve(12,1,SHA,"",verified=True),"BLOCKED_NO_TOKEN")
    def test_wrong_returned_ref(self):
        self.assertEqual(reserve(12,1,SHA,"token",verified=True,opener=lambda *a,**k:Response({"ref":"other"})),"BLOCKED_UNVERIFIED_RESERVATION")
    def test_network_failure(self):
        def fail(*a,**k):raise OSError("offline")
        self.assertEqual(reserve(12,1,SHA,"token",verified=True,opener=fail),"BLOCKED_RESERVATION_API_ERROR")
if __name__=="__main__":unittest.main(verbosity=2)
