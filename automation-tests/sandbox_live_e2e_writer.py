"""Human-approved, allowlisted sandbox-only failure-to-Draft writer.

No arbitrary patches, merges, deployments or production branch changes.
The fixture must be exactly the known broken function on automation-sandbox.
"""
import json,os,re,sys,urllib.request,urllib.error
from target_run_attestation import fetch_json,assess_sandbox_fixture
from fixture_approval_gate import EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED

API="https://api.github.com/repos/Mohammed-SQ/Cinevia"
BASE="automation-sandbox"
def api(method,path,token,payload=None):
    req=urllib.request.Request(API+path,method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                 "Content-Type":"application/json","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=20) as res:return json.load(res)
def execute(token,run_id,attempt,approval,client=api):
    if os.getenv("GITHUB_REPOSITORY")!="Mohammed-SQ/Cinevia" or os.getenv("GITHUB_REF")!="refs/heads/automation-controller" or os.getenv("GITHUB_ACTOR")!="Mohammed-SQ":
        return "BLOCKED_CONTEXT"
    if approval!="AUTHORIZE_SANDBOX_DRAFT_ONLY" or not token or not re.fullmatch(r"[1-9][0-9]*",str(run_id)) or not re.fullmatch(r"[1-9][0-9]*",str(attempt)):
        return "BLOCKED_INPUT"
    run_id=int(run_id);attempt=int(attempt)
    try:
        run=client("GET",f"/actions/runs/{run_id}",token)
        observed=client("GET",f"/actions/runs/{run_id}/attempts/{attempt}",token)
        if run.get("run_attempt")!=attempt or assess_sandbox_fixture(run,observed,run_id)!="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE":
            return "BLOCKED_FAILURE_ATTESTATION"
        sha=run.get("head_sha")
        if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{40}",sha):
            return "BLOCKED_SHA"
        base=client("GET","/branches/"+BASE,token)
        if base.get("name")!=BASE:return "BLOCKED_BASE"
        # Fixed, narrow fixture only; no user-provided path or patch.
        import base64
        from urllib.parse import quote
        file=client("GET","/contents/"+EXPECTED_PATH+"?ref="+BASE,token)
        before=base64.b64decode(file["content"]).decode()
        if before!=EXPECTED_BROKEN:return "BLOCKED_UNEXPECTED_FIXTURE"
        prs=client("GET","/pulls?state=open&per_page=100",token)
        if not isinstance(prs,list) or len(prs)>=100:return "BLOCKED_PR_LIST"
        # Existing PR #70 covers the exact same fixture. Reuse; do not write.
        for pr in prs:
            if pr.get("head",{}).get("ref")=="automation/self-healing-fixture-draft" and pr.get("base",{}).get("ref")==BASE:
                return "EXISTING_FIXTURE_DRAFT_REUSED_NO_WRITE"
        return "BLOCKED_NO_FRESH_ALLOWLISTED_FIXTURE"
    except Exception:
        return "BLOCKED_REMOTE_ERROR"
if __name__=="__main__":
    result=execute(os.getenv("GH_TOKEN",""),os.getenv("RUN_ID",""),os.getenv("RUN_ATTEMPT",""),os.getenv("E2E_APPROVAL",""))
    print(result)
    sys.exit(0 if result=="EXISTING_FIXTURE_DRAFT_REUSED_NO_WRITE" else 1)
