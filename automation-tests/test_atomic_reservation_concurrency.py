"""Two simultaneous requests compete for one GitHub-style create-ref.

This is a deterministic in-memory concurrency test, NOT a live GitHub write.
"""
import io
import json
import sys
import threading
import unittest
import urllib.error
sys.path.insert(0,"automation-tests")
from atomic_replay_reservation import reserve, reservation_ref

SHA="a"*40

class Response:
    status=201
    def __init__(self,ref):
        self.stream=io.BytesIO(json.dumps({"ref":ref}).encode())
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def read(self,*args):return self.stream.read(*args)

class AtomicServer:
    def __init__(self):
        self.lock=threading.Lock()
        self.refs=set()
        self.requests=0
    def create(self,request,timeout=20):
        payload=json.loads(request.data)
        ref=payload["ref"]
        with self.lock:
            self.requests+=1
            if ref in self.refs:
                raise urllib.error.HTTPError(request.full_url,422,"already exists",{},None)
            self.refs.add(ref)
            return Response(ref)

class Tests(unittest.TestCase):
    def test_two_simultaneous_attempts_one_winner(self):
        server=AtomicServer()
        start=threading.Barrier(3)
        outcomes=[]
        lock=threading.Lock()
        def worker():
            start.wait(timeout=5)
            result=reserve(49921217848,1,SHA,"mock",verified=True,opener=server.create)
            with lock:outcomes.append(result)
        threads=[threading.Thread(target=worker) for _ in range(2)]
        for t in threads:t.start()
        start.wait(timeout=5)
        for t in threads:t.join(timeout=5)
        self.assertTrue(all(not t.is_alive() for t in threads))
        self.assertCountEqual(outcomes,[
            "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION",
            "BLOCKED_ALREADY_RESERVED_OR_INVALID"])
        self.assertEqual(server.refs,{reservation_ref(49921217848,1)})
        self.assertEqual(server.requests,2)

    def test_separate_attempts_get_distinct_reservations(self):
        server=AtomicServer()
        self.assertEqual(reserve(123,1,SHA,"mock",verified=True,opener=server.create),
            "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION")
        self.assertEqual(reserve(123,2,SHA,"mock",verified=True,opener=server.create),
            "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION")
        self.assertEqual(len(server.refs),2)

if __name__=="__main__":unittest.main(verbosity=2)
