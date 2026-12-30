"""Explicitly opt-in, one-time marker only; NEVER creates Draft PR or repair."""
import os
import re
from live_prewrite_dispatch import execute
from atomic_replay_reservation import reserve
from runner_bound_approval import from_environment

def run(env, live_check=execute, reserve_fn=reserve):
    if env.get("RESERVATION_CONFIRMATION") != "RESERVE_SANDBOX_APPROVAL_ONCE":
        return "BLOCKED_RESERVATION_CONFIRMATION"
    if (env.get("RUNNER_REPOSITORY") != "Mohammed-SQ/Cinevia"
            or env.get("RUNNER_ACTOR") != "Mohammed-SQ"
            or env.get("RUNNER_TRIGGERING_ACTOR") != "Mohammed-SQ"
            or env.get("RUNNER_EVENT") != "workflow_dispatch"
            or env.get("RUNNER_REF") != "refs/heads/automation-controller"
            or env.get("RUNNER_WORKFLOW_REF") !=
               "Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller"):
        return "BLOCKED_RUNNER_CONTEXT"
    # The existing read-only gate expects its original workflow identity.
    # Never spoof it: instead fail closed until the shared identity policy
    # explicitly supports this dedicated workflow.
    if from_environment(env) != "TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_SHARED_APPROVAL_POLICY"
    if live_check(env) != "LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_LIVE_CHECK"
    if not re.fullmatch(r"[0-9a-f]{40}", env.get("GITHUB_SHA","")):
        return "BLOCKED_SHA"
    return reserve_fn(int(env["TARGET_RUN_ID"]),int(env["TARGET_ATTEMPT"]),
                      env["GITHUB_SHA"],env.get("GH_TOKEN",""),verified=True)

if __name__=="__main__":
    result=run(os.environ)
    print("RESERVATION:",result)
    print("No Draft PR, repair, merge or deploy.")
    if result!="RESERVATION_CREATED_NO_WRITE_AUTHORIZATION":
        raise SystemExit(1)
