"""Read-only dispatch guard. Does not create or authorize Draft PRs."""
import os
import re

def check(run_id, attempt, repository, actor, ref, event):
    if repository != "Mohammed-SQ/Cinevia" or actor != "Mohammed-SQ":
        return "BLOCKED_CONTEXT"
    if ref != "refs/heads/automation-controller" or event != "workflow_dispatch":
        return "BLOCKED_CONTEXT"
    if not isinstance(run_id,str) or not re.fullmatch(r"[1-9][0-9]{0,19}",run_id):
        return "BLOCKED_TARGET"
    if not isinstance(attempt,str) or not re.fullmatch(r"[1-9][0-9]{0,5}",attempt):
        return "BLOCKED_ATTEMPT"
    return "CONCURRENCY_GUARD_READ_ONLY"

if __name__=="__main__":
    outcome=check(os.environ.get("TARGET_RUN_ID"),os.environ.get("TARGET_ATTEMPT"),
                  os.environ.get("GITHUB_REPOSITORY"),os.environ.get("GITHUB_ACTOR"),
                  os.environ.get("GITHUB_REF"),os.environ.get("GITHUB_EVENT_NAME"))
    print("GUARD:",outcome)
    print("No PR, branch, repair, merge or deployment created.")
    if outcome != "CONCURRENCY_GUARD_READ_ONLY":
        raise SystemExit(1)
