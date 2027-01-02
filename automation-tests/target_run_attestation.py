"""Read-only attestation of a sandbox failed run and exact attempt.

Not a write authorization; actual reservation must revalidate immediately before
a one-time atomic marker creation.
"""
import json
import urllib.request
import urllib.parse

API="https://api.github.com/repos/Mohammed-SQ/Cinevia"

def assess(run, attempt, run_id):
    if not isinstance(run,dict) or not isinstance(attempt,dict):
        return "BLOCKED_MALFORMED_RUN"
    if run.get("id")!=run_id or run.get("repository",{}).get("full_name")!="Mohammed-SQ/Cinevia":
        return "BLOCKED_WRONG_REPOSITORY_OR_RUN"
    if run.get("head_branch")!="automation-controller" or run.get("event") not in ("push","workflow_dispatch"):
        return "BLOCKED_UNTRUSTED_RUN_SOURCE"
    if run.get("status")!="completed" or run.get("conclusion")!="failure":
        return "BLOCKED_NOT_FAILED"
    if attempt.get("run_attempt")!=run.get("run_attempt") or attempt.get("id")!=run_id:
        return "BLOCKED_ATTEMPT_MISMATCH"
    if attempt.get("status")!="completed" or attempt.get("conclusion")!="failure":
        return "BLOCKED_ATTEMPT_NOT_FAILED"
    return "ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE"

def fetch_json(path,token,opener=None):
    request=urllib.request.Request(API+path,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28"})
    with (opener or urllib.request.urlopen)(request,timeout=20) as response:
        return json.load(response)

def inspect(run_id, attempt_number, token, fetch=fetch_json):
    if type(run_id) is not int or run_id<=0 or type(attempt_number) is not int or attempt_number<=0 or not token:
        return "BLOCKED_INVALID_TARGET"
    try:
        run=fetch(f"/actions/runs/{run_id}",token)
        attempt=fetch(f"/actions/runs/{run_id}/attempts/{attempt_number}",token)
        if not isinstance(run,dict) or run.get("run_attempt")!=attempt_number:
            return "BLOCKED_ATTEMPT_MISMATCH"
        return assess(run,attempt,run_id)
    except Exception:
        return "BLOCKED_API_ERROR"

def assess_sandbox_fixture(run, attempt, run_id):
    """Exact sandbox workflow attestation, separate from controller-run policy."""
    if not isinstance(run,dict) or not isinstance(attempt,dict):
        return "BLOCKED_MALFORMED_RUN"
    if (run.get("path")!=".github/workflows/self-healing-test.yml"
        or run.get("name")!="CINEVIA Self-Healing Test"
        or run.get("head_branch")!="automation-sandbox"):
        return "BLOCKED_UNTRUSTED_SANDBOX_WORKFLOW"
    # Reuse the strict run/attempt/failure checks without weakening original policy.
    scoped=dict(run,head_branch="automation-controller")
    return assess(scoped,attempt,run_id)

def assess_v2_fixture(run, attempt, run_id):
    """Attest only the explicitly allowlisted V2 isolated sandbox assertion workflow."""
    if not isinstance(run,dict) or not isinstance(attempt,dict):
        return "BLOCKED_MALFORMED_RUN"
    if (run.get("id")!=run_id
        or run.get("repository",{}).get("full_name")!="Mohammed-SQ/Cinevia"
        or run.get("path")!=".github/workflows/self-healing-e2e-fixture-v2.yml"
        or run.get("name")!="CINEVIA Isolated E2E Fixture V2"
        or run.get("head_branch")!="automation-sandbox"
        or run.get("event")!="workflow_dispatch"
        or run.get("status")!="completed" or run.get("conclusion")!="failure"
        or run.get("run_attempt")!=1
        or run.get("head_sha")!="2df47ba6f785f6debec5f88b574b4bf6581115f9"):
        return "BLOCKED_UNTRUSTED_V2_RUN"
    if attempt.get("id")!=run_id or attempt.get("run_attempt")!=1 or attempt.get("status")!="completed" or attempt.get("conclusion")!="failure":
        return "BLOCKED_ATTEMPT_MISMATCH"
    return "ATTESTED_V2_SANDBOX_FAILURE_REVIEW_ONLY_NO_WRITE"
