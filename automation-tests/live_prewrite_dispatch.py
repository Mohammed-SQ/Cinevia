"""Live, read-only dispatch gate. Never creates a branch, PR, or approval."""
import os
from runner_bound_approval import from_environment
from attempt_bound_remote_review import review

def execute(env, review_fn=review):
    approval=from_environment(env)
    if approval!="TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_DISPATCH:"+approval
    try:
        run_id=int(env["TARGET_RUN_ID"])
        attempt=int(env["TARGET_ATTEMPT"])
        token=env["GH_TOKEN"]
        if not token:
            return "BLOCKED_MISSING_TOKEN"
        result=review_fn(run_id,attempt,run_id,attempt,True,token)
    except Exception:
        return "BLOCKED_LIVE_CHECK_ERROR"
    if result!="ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_REVIEW:"+result
    return "LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE"

if __name__=="__main__":
    result=execute(os.environ)
    print("LIVE_PREWRITE_GATE:",result)
    print("No write authorized, no Draft PR created.")
    if result!="LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE":
        raise SystemExit(1)
