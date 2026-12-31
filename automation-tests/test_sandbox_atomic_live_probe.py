import os,sys,unittest,threading,urllib.error
from unittest.mock import patch
sys.path.insert(0,"automation-tests")
from sandbox_atomic_live_probe import compete,probe_ref
SHA="a"*40
REF=probe_ref(49921217848,1)
class Server:
    def __init__(self):self.lock=threading.Lock();self.current=None;self.writes=0
    def call(self,token,path,payload=None):
        with self.lock:
            if payload is None:
                if self.current is None:raise urllib.error.HTTPError("url",404,"missing",{},None)
                return 200,{"ref":REF,"object":{"type":"commit","sha":self.current}}
            self.writes+=1
            if self.current is not None:raise urllib.error.HTTPError("url",422,"exists",{},None)
            self.current=payload["sha"]
            return 201,{"ref":REF}
class Tests(unittest.TestCase):
    def test_two_contenders_one_winner(self):
        s=Server()
        self.assertEqual(compete(REF,SHA,"mock",s.call),"ONE_ISOLATED_PROBE_REF_CREATED_SECOND_BLOCKED")
        self.assertEqual(s.writes,2)
    def test_rerun_reuses_verified_ref_without_write(self):
        s=Server();s.current=SHA
        self.assertEqual(compete(REF,SHA,"mock",s.call),"EXISTING_ISOLATED_PROBE_VERIFIED_NO_WRITE")
        self.assertEqual(s.writes,0)
    def test_mismatch_blocks(self):
        s=Server();s.current="b"*40
        self.assertEqual(compete(REF,SHA,"mock",s.call),"BLOCKED_PRECHECK_BLOCKED_MISMATCH")
        self.assertEqual(s.writes,0)
    def test_api_failure_blocks(self):
        def forbidden(*args):raise urllib.error.HTTPError("url",403,"forbidden",{},None)
        self.assertEqual(compete(REF,SHA,"mock",forbidden),"BLOCKED_PRECHECK_BLOCKED_LOOKUP")
if __name__=="__main__":unittest.main(verbosity=2)
