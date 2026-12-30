"""Dedicated reservation workflow identity validation. Review only; no writes."""
import os
import re
EXPECTED="Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller"

def verify(env):
    if (env.get("RUNNER_REPOSITORY")!="Mohammed-SQ/Cinevia" or
        env.get("RUNNER_ACTOR")!="Mohammed-SQ" or
        env.get("RUNNER_TRIGGERING_ACTOR")!="Mohammed-SQ" or
        env.get("RUNNER_EVENT")!="workflow_dispatch" or
        env.get("RUNNER_REF")!="refs/heads/automation-controller" or
        env.get("RUNNER_WORKFLOW_REF")!=EXPECTED):
        return "BLOCKED_RUNNER_CONTEXT"
    if env.get("RESERVATION_CONFIRMATION")!="REVIEW_SANDBOX_RESERVATION":
        return "BLOCKED_RESERVATION_CONFIRMATION"
    if not re.fullmatch(r"[1-9][0-9]{0,19}",env.get("TARGET_RUN_ID","")):
        return "BLOCKED_INVALID_TARGET"
    if not re.fullmatch(r"[1-9][0-9]{0,5}",env.get("TARGET_ATTEMPT","")):
        return "BLOCKED_INVALID_ATTEMPT"
    if not re.fullmatch(r"[0-9a-f]{40}",env.get("GITHUB_SHA","")):
        return "BLOCKED_SHA"
    return "RESERVATION_IDENTITY_REVIEW_ONLY_NO_WRITE"

if __name__=="__main__":
    result=verify(os.environ)
    print("RESERVATION_IDENTITY:",result)
    if result!="RESERVATION_IDENTITY_REVIEW_ONLY_NO_WRITE":
        raise SystemExit(1)
