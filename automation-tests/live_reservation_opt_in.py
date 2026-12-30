"""Read-only reservation readiness review; never calls the GitHub create-ref API."""
import os
import re
from runner_bound_approval import from_environment

EXPECTED_WORKFLOW = "Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller"

def run(env, live_check=None):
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
    # Shared policy is intentionally unchanged: it authorizes only the original
    # read-only guard. The dedicated workflow remains blocked until a separate
    # identity-policy review. No write-capable path exists in this module.
    if from_environment(env) != "TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_SHARED_APPROVAL_POLICY"
    return "RESERVATION_REVIEW_ONLY_NO_WRITE"

if __name__=="__main__":
    outcome=run(os.environ)
    print("RESERVATION_REVIEW:",outcome)
    print("No Git ref, branch, Draft PR, repair, merge, or deploy created.")
    if outcome != "RESERVATION_REVIEW_ONLY_NO_WRITE":
        raise SystemExit(1)
