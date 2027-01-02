"""One batch of negative, replay, race, partial-failure and success contracts.
All GitHub API calls are simulated; no network writes or workflow dispatch.
"""
import base64
import os
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sandbox_fresh_e2e_writer as w

SHA = "a" * 40
RID = 900123
FIXED_NOW = datetime(2027, 1, 2, 2, 10, tzinfo=timezone.utc)
BROKEN = base64.b64encode(w.BROKEN.encode()).decode()
class FakeAPI:
    def __init__(self, overrides=None):
        self.calls=[]
        self.overrides=overrides or {}
    def __call__(self,method,path,token,payload=None):
        self.calls.append((method,path))
        key=(method,path)
        if key in self.overrides:
            value=self.overrides[key]
            if isinstance(value,Exception):raise value
            return value
        if path==f"/actions/runs/{RID}":
            return {"id":RID,"run_attempt":1,"repository":{"full_name":"Mohammed-SQ/Cinevia"},
              "head_branch":w.BASE,"head_sha":SHA,"path":w.WORKFLOW,
              "event":"workflow_dispatch","status":"completed","conclusion":"failure",
              "created_at":"2027-01-02T02:00:00Z""}
        if path==f"/actions/runs/{RID}/attempts/1":
            return {"id":RID,"run_attempt":1,"status":"completed","conclusion":"failure"}
        if path==f"/actions/runs/{RID}/attempts/1/jobs?per_page=100":
            return {"total_count":1,"jobs":[{"name":"isolated-failure","conclusion":"failure",
              "steps":[{"name":"Verify real sandbox arithmetic assertion","conclusion":"failure"}]}]}
        if path=="/branches/"+w.BASE:return {"commit":{"sha":SHA}}
        if path=="/contents/"+w.FIXTURE+"?ref="+SHA:return {"content":BROKEN,"sha":"file-sha"}
        if path=="/pulls?state=open&per_page=100":return []
        if method=="POST" and path=="/git/refs":return {"ref":payload["ref"]}
        if method=="PUT" and path=="/contents/"+w.FIXTURE:return {"commit":{"sha":"new-sha"}}
        if path=="/compare/"+w.BASE+"...automation/self-healing-live-"+str(RID)+"-1":
            return {"files":[{"filename":w.FIXTURE,"status":"modified"}]}
        if method=="POST" and path=="/pulls":
            return {"draft":True,"base":{"ref":w.BASE},"head":{"ref":payload["head"]}}
        raise AssertionError((method,path))
    def writes(self):
        return [x for x in self.calls if x[0]!="GET"]

class WriterContracts(unittest.TestCase):
    def run_case(self,overrides=None):
        api=FakeAPI(overrides)
        with patch.dict(os.environ,{"GITHUB_REPOSITORY":"Mohammed-SQ/Cinevia",
          "GITHUB_REF":"refs/heads/automation-controller","GITHUB_ACTOR":"Mohammed-SQ"}):
            result=w.run("test-token",str(RID),"1","AUTHORIZE_SANDBOX_DRAFT_ONLY",client=api,clock=lambda: FIXED_NOW)
        return result,api
    def test_01_success_draft_only(self):
        result,api=self.run_case()
        self.assertEqual(result,"NEW_SANDBOX_DRAFT_CREATED_NO_MERGE_NO_DEPLOY")
        self.assertEqual([p for m,p in api.writes()].count("/pulls"),1)
        self.assertEqual(len(api.writes()),4)
    def test_02_historical_run_blocks_all_writes(self):
        key=("GET",f"/actions/runs/{RID}")
        value=FakeAPI()( "GET",key[1],"t")
        value["created_at"]="2026-12-31T00:00:00Z"
        result,api=self.run_case({key:value})
        self.assertEqual(result,"BLOCKED_HISTORICAL_RUN")
        self.assertFalse(api.writes())
    def test_03_wrong_attestation_blocks_all_writes(self):
        result,api=self.run_case({("GET",f"/actions/runs/{RID}/attempts/1"):
          {"id":RID,"run_attempt":1,"status":"completed","conclusion":"success"}})
        self.assertEqual(result,"BLOCKED_ATTESTATION")
        self.assertFalse(api.writes())
    def test_04_duplicate_blocks_before_reservation(self):
        result,api=self.run_case({("GET","/pulls?state=open&per_page=100"):
          [{"head":{"ref":f"automation/self-healing-live-{RID}-1"}}]})
        self.assertEqual(result,"BLOCKED_EXISTING_DRAFT_REVIEW")
        self.assertFalse(api.writes())
    def test_05_base_race_blocks_before_reservation(self):
        result,api=self.run_case({("GET","/branches/"+w.BASE):{"commit":{"sha":"b"*40}}})
        self.assertIn(result,("BLOCKED_BASE_MOVED","BLOCKED_BASE_CHANGED_PREWRITE"))
        self.assertFalse(api.writes())
    def test_06_reservation_uncertainty_blocks_draft(self):
        key=("POST","/git/refs")
        result,api=self.run_case({key:RuntimeError("uncertain")})
        self.assertEqual(result,"BLOCKED_REMOTE_UNCERTAIN_MANUAL_REVIEW")
        self.assertNotIn(("POST","/pulls"),api.calls)
    def test_07_patch_scope_failure_blocks_draft(self):
        path=f"/compare/{w.BASE}...automation/self-healing-live-{RID}-1"
        result,api=self.run_case({("GET",path):{"files":[{"filename":"unexpected.txt","status":"added"}]}})
        self.assertEqual(result,"BLOCKED_POSTWRITE_SCOPE_MANUAL_REVIEW")
        self.assertNotIn(("POST","/pulls"),api.calls)
    def test_08_partial_draft_response_requires_review(self):
        result,api=self.run_case({("POST","/pulls"):{"draft":False}})
        self.assertEqual(result,"BLOCKED_DRAFT_UNCERTAIN_MANUAL_REVIEW")
        self.assertEqual([p for m,p in api.writes()].count("/pulls"),1)
    def test_09_future_timestamp_blocks_before_write(self):
        key=("GET",f"/actions/runs/{RID}")
        value=FakeAPI()("GET",key[1],"t")
        value["created_at"]="2099-01-01T00:00:00Z"
        result,api=self.run_case({key:value})
        self.assertEqual(result,"BLOCKED_HISTORICAL_RUN")
        self.assertFalse(api.writes())
    def test_10_wrong_actor_blocks_before_network(self):
        api=FakeAPI()
        with patch.dict(os.environ,{"GITHUB_REPOSITORY":"Mohammed-SQ/Cinevia",
          "GITHUB_REF":"refs/heads/automation-controller","GITHUB_ACTOR":"unknown"}):
            result=w.run("test-token",str(RID),"1","AUTHORIZE_SANDBOX_DRAFT_ONLY",client=api,clock=lambda: FIXED_NOW)
        self.assertEqual(result,"BLOCKED_CONTEXT_OR_APPROVAL")
        self.assertFalse(api.calls)
if __name__=="__main__":unittest.main(verbosity=2)
