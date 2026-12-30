"""Read-only composition before any durable reservation.

Never call reserve() here: a reservation is a persistent GitHub write and must
only occur in a separately approved, narrowly scoped workflow.
"""
import re
from live_prewrite_dispatch import execute
from atomic_replay_reservation import reservation_ref

def evaluate(env, live_check=execute):
    outcome=live_check(env)
    if outcome!="LIVE_PREWRITE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_PREWRITE:"+outcome
    run=env.get("TARGET_RUN_ID","")
    attempt=env.get("TARGET_ATTEMPT","")
    sha=env.get("GITHUB_SHA","")
    if (not isinstance(run,str) or not re.fullmatch(r"[1-9][0-9]{0,19}",run)
            or not isinstance(attempt,str) or not re.fullmatch(r"[1-9][0-9]{0,5}",attempt)):
        return "BLOCKED_INVALID_RESERVATION_TARGET"
    if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{40}",sha):
        return "BLOCKED_INVALID_COMMIT"
    ref=reservation_ref(int(run),int(attempt))
    return "RESERVATION_PLAN_REVIEW_ONLY_NO_WRITE:"+ref

if __name__=="__main__":
    import os
    outcome=evaluate(os.environ)
    print("RESERVATION_BRIDGE:",outcome)
    print("No reservation, branch, or Draft PR created.")
    if not outcome.startswith("RESERVATION_PLAN_REVIEW_ONLY_NO_WRITE:"):
        raise SystemExit(1)
