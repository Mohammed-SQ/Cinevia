"""Read-only reservation readiness review; never calls the GitHub create-ref API."""
import os
import re
from reservation_readonly_identity import verify
from target_run_attestation import inspect as inspect_run
from attempt_bound_remote_review import review as review_remote

EXPECTED_WORKFLOW = "Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller"

def run(env, attest=inspect_run, remote_check=review_remote):
    if env.get("RESERVATION_CONFIRMATION") != "REVIEW_SANDBOX_RESERVATION":
        return "BLOCKED_RESERVATION_CONFIRMATION"
    if (env.get("RUNNER_REPOSITORY") != "Mohammed-SQ/Cinevia"
            or env.get("RUNNER_ACTOR") != "Mohammed-SQ"
            or env.get("RUNNER_TRIGGERING_ACTOR") != "Mohammed-SQ"
            or env.get("RUNNER_EVENT") != "workflow_dispatch"
            or env.get("RUNNER_REF") != "refs/heads/automation-controller"
            or env.get("RUNNER_WORKFLOW_REF") != EXPECTED_WORKFLOW):
        return "BLOCKED_RUNNER_CONTEXT"
    if not re.fullmatch(r"[1-9][0-9]{0,19}",env.get("TARGET_RUN_ID","")):
        return "BLOCKED_INVALID_TARGET"
    if not re.fullmatch(r"[1-9][0-9]{0,5}",env.get("TARGET_ATTEMPT","")):
        return "BLOCKED_INVALID_ATTEMPT"
    if not re.fullmatch(r"[0-9a-f]{40}",env.get("GITHUB_SHA","")):
        return "BLOCKED_SHA"
    if verify(env) != "RESERVATION_IDENTITY_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_SHARED_APPROVAL_POLICY"
    token=env.get("GH_TOKEN","")
    if not isinstance(token,str) or not token:
        return "BLOCKED_MISSING_TOKEN"
    run_id=int(env["TARGET_RUN_ID"])
    attempt=int(env["TARGET_ATTEMPT"])
    try:
        result=attest(run_id,attempt,token)
        if result!="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE":
            return "BLOCKED_ATTESTATION:"+str(result)
        result=remote_check(run_id,attempt,run_id,attempt,True,token)
        if result!="ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE":
            return "BLOCKED_REMOTE_REVIEW:"+str(result)
    except Exception:
        return "BLOCKED_LIVE_API_ERROR"
    return "RESERVATION_REVIEW_ONLY_NO_WRITE"

if __name__=="__main__":
    outcome=run(os.environ)
    print("RESERVATION_REVIEW:",outcome)
    print("No Git ref, branch, Draft PR, repair, merge, or deploy created.")
    if outcome != "RESERVATION_REVIEW_ONLY_NO_WRITE":
        raise SystemExit(1)
