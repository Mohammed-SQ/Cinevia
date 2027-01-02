"""Fail-closed preflight for isolated V2 failure evidence.

The V2 run is NOT a valid repair signal unless the fixture exists at the
failed run's exact commit. A missing file must not authorize a writer.
"""
import base64
import re

REPO="Mohammed-SQ/Cinevia"
WORKFLOW=".github/workflows/self-healing-e2e-fixture-v2.yml"
FIXTURE="automation-tests/self_healing_e2e_fixture_case2.py"
EXPECTED="def multiply(a, b):\n    return a + b\n"

def verify(run, fixture_response):
    if not isinstance(run,dict):
        return "BLOCKED_RUN"
    if (run.get("repository",{}).get("full_name")!=REPO
        or run.get("path")!=WORKFLOW
        or run.get("name")!="CINEVIA Isolated E2E Fixture V2"
        or run.get("head_branch")!="automation-sandbox"
        or run.get("event")!="workflow_dispatch"
        or run.get("status")!="completed"
        or run.get("conclusion")!="failure"
        or not re.fullmatch(r"[0-9a-f]{40}",str(run.get("head_sha","")))):
        return "BLOCKED_RUN"
    if not isinstance(fixture_response,dict):
        return "BLOCKED_MISSING_FIXTURE_AT_FAILED_SHA"
    try:
        content=base64.b64decode(fixture_response["content"],validate=False).decode()
    except Exception:
        return "BLOCKED_MALFORMED_FIXTURE"
    if content.strip()!=EXPECTED.strip():
        return "BLOCKED_WRONG_FIXTURE"
    return "FIXTURE_PRESENT_BUT_FAILURE_REASON_STILL_REQUIRES_LOG_VERIFICATION"

def verify_live_v2(token,client=None):
    """Pin exact run and source commit; verify the failed assertion step.
    Read-only. Does not grant reservation or Draft writer authorization.
    """
    import json,urllib.request,urllib.parse
    run_id=53219882817
    sha="2df47ba6f785f6debec5f88b574b4bf6581115f9"
    if not token:return "BLOCKED_TOKEN"
    def fetch(endpoint):
        if client is not None:return client(endpoint)
        req=urllib.request.Request("https://api.github.com/repos/"+REPO+endpoint,
            headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json"})
        with urllib.request.urlopen(req,timeout=20) as response:return json.load(response)
    try:
        run=fetch(f"/actions/runs/{run_id}")
        if run.get("id")!=run_id or run.get("run_attempt")!=1 or run.get("head_sha")!=sha:
            return "BLOCKED_WRONG_RUN"
        if run.get("repository",{}).get("full_name")!=REPO:return "BLOCKED_WRONG_REPO"\n        fixture=fetch("/contents/"+FIXTURE+"?ref="+sha)
        verdict=verify(run,fixture)
        if verdict!="FIXTURE_PRESENT_BUT_FAILURE_REASON_STILL_REQUIRES_LOG_VERIFICATION":
            return verdict
        jobs=fetch(f"/actions/runs/{run_id}/attempts/1/jobs?per_page=100")
        items=jobs.get("jobs",[])
        if jobs.get("total_count")!=1 or len(items)!=1:
            return "BLOCKED_JOB_LIST"
        job=items[0]
        if job.get("conclusion")!="failure" or job.get("name")!="isolated-failure":
            return "BLOCKED_JOB"
        steps=job.get("steps",[])
        failed=[s for s in steps if s.get("conclusion")=="failure"]
        if len(failed)!=1 or failed[0].get("name")!="Verify real sandbox arithmetic assertion":
            return "BLOCKED_FAILURE_STEP"
        # The exact workflow is intentionally assertion-failing. Confirm the fixed
        # failure marker is present in the raw step log before attesting the run.
        logs=fetch(f"/actions/runs/{run_id}/logs")
        if not isinstance(logs,str) or "SANDBOX_E2E_V2_MULTIPLY_ASSERTION_FAILED" not in logs:
            return "BLOCKED_FAILURE_LOG_MARKER"
        return "V2_FAILED_ASSERTION_STEP_ATTESTED_READ_ONLY_NO_WRITE"
    except Exception:
        return "BLOCKED_REMOTE_API"
if __name__=="__main__":
    import os,sys
    result=verify_live_v2(os.environ.get("GH_TOKEN",""))
    print("V2_LIVE:",result)
    sys.exit(0 if result=="V2_FAILED_ASSERTION_STEP_ATTESTED_READ_ONLY_NO_WRITE" else 1)
