"""Approved isolated atomic Git-ref contention probe; never a repair authorization."""
import concurrent.futures
import json
import os
import re
import sys
import urllib.error
import urllib.request
from atomic_replay_reservation import reservation_ref
from target_run_attestation import fetch_json, assess_sandbox_fixture

API="https://api.github.com/repos/Mohammed-SQ/Cinevia"
def probe_ref(run_id,attempt):
    return reservation_ref(run_id,attempt).replace(
        "refs/heads/automation-approval-used/","refs/heads/automation-atomic-probe/")

def request(token,path,payload=None):
    headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
             "Content-Type":"application/json","X-GitHub-Api-Version":"2022-11-28"}
    req=urllib.request.Request(API+path,headers=headers,
        data=json.dumps(payload).encode() if payload is not None else None,
        method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req,timeout=20) as response:
        return response.status,json.load(response)

def existing_ref(ref,sha,token,client=request):
    try:
        status,body=client(token,"/git/ref/"+ref.removeprefix("refs/"))
    except urllib.error.HTTPError as e:
        return "ABSENT" if e.code==404 else "BLOCKED_LOOKUP"
    except Exception:
        return "BLOCKED_LOOKUP"
    if status!=200 or not isinstance(body,dict) or body.get("ref")!=ref:
        return "BLOCKED_LOOKUP"
    obj=body.get("object") or {}
    return "EXISTS_MATCHING" if obj.get("type")=="commit" and obj.get("sha")==sha else "BLOCKED_MISMATCH"

def create_probe_ref(ref,sha,token,client=request):
    try:
        status,body=client(token,"/git/refs",{"ref":ref,"sha":sha})
        return "CREATED" if status==201 and isinstance(body,dict) and body.get("ref")==ref else "BLOCKED_CREATE"
    except urllib.error.HTTPError as e:
        # A 422 alone does NOT prove a duplicate; verify the ref separately.
        return "CONFLICT_UNVERIFIED" if e.code==422 else "BLOCKED_CREATE"
    except Exception:
        return "BLOCKED_CREATE"

def compete(ref,sha,token,client=request):
    state=existing_ref(ref,sha,token,client)
    if state=="EXISTS_MATCHING":
        return "EXISTING_ISOLATED_PROBE_VERIFIED_NO_WRITE"
    if state!="ABSENT":
        return "BLOCKED_PRECHECK_"+state
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:create_probe_ref(ref,sha,token,client),range(2)))
    final=existing_ref(ref,sha,token,client)
    if final!="EXISTS_MATCHING":
        return "BLOCKED_FINAL_VERIFICATION_"+final
    if sorted(results)==["CONFLICT_UNVERIFIED","CREATED"]:
        return "ONE_ISOLATED_PROBE_REF_CREATED_SECOND_BLOCKED"
    return "BLOCKED_UNEXPECTED_CONCURRENCY_RESULT_"+",".join(sorted(results))

def probe(run_id,attempt,sha,token,client=request,fetch=fetch_json):
    if os.getenv("GITHUB_REPOSITORY")!="Mohammed-SQ/Cinevia" or os.getenv("GITHUB_REF")!="refs/heads/automation-controller":
        return "BLOCKED_CONTEXT"
    if os.getenv("GITHUB_ACTOR")!="Mohammed-SQ" or os.getenv("SANDBOX_APPROVAL_CONFIRMED")!="PROBE_ATOMIC_REF_ONCE":
        return "BLOCKED_APPROVAL"
    if run_id!=49921217848 or attempt!=1 or not token or not isinstance(sha,str) or not re.fullmatch("[0-9a-f]{40}",sha):
        return "BLOCKED_TARGET"
    try:
        run=fetch(f"/actions/runs/{run_id}",token)
        observed=fetch(f"/actions/runs/{run_id}/attempts/{attempt}",token)
        if run.get("run_attempt")!=attempt or run.get("head_sha")!=sha or assess_sandbox_fixture(run,observed,run_id)!="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE":
            return "BLOCKED_ATTESTATION"
    except Exception:
        return "BLOCKED_ATTESTATION_API"
    return compete(probe_ref(run_id,attempt),sha,token,client)

if __name__=="__main__":
    result=probe(int(os.environ["TARGET_RUN_ID"]),int(os.environ["TARGET_ATTEMPT"]),
                 os.environ["TARGET_SHA"],os.environ["GH_TOKEN"])
    print(result)
    sys.exit(0 if result in ("ONE_ISOLATED_PROBE_REF_CREATED_SECOND_BLOCKED",
                             "EXISTING_ISOLATED_PROBE_VERIFIED_NO_WRITE") else 1)
