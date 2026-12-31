"""One-time isolated GitHub create-ref contention probe.

Not a production replay reservation or authorization to create Draft PRs.
Requires a human-approved environment in the calling workflow.
"""
import concurrent.futures
import os
import re
import sys
from atomic_replay_reservation import reserve

def probe(run_id,attempt,sha,token):
    if os.getenv("GITHUB_REPOSITORY")!="Mohammed-SQ/Cinevia":
        return "BLOCKED_REPOSITORY"
    if os.getenv("GITHUB_REF")!="refs/heads/automation-controller":
        return "BLOCKED_REF"
    if os.getenv("GITHUB_ACTOR")!="Mohammed-SQ":
        return "BLOCKED_ACTOR"
    if os.getenv("SANDBOX_APPROVAL_CONFIRMED")!="PROBE_ATOMIC_REF_ONCE":
        return "BLOCKED_CONFIRMATION"
    if type(run_id) is not int or type(attempt) is not int or run_id<=0 or attempt<=0:
        return "BLOCKED_TARGET"
    if not isinstance(sha,str) or re.fullmatch(r"[0-9a-f]{40}",sha) is None or not token:
        return "BLOCKED_INPUT"
    # The reservation primitive itself makes the atomic create-ref call.
    # Both workers start together; the GitHub API must accept only one.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        results=list(executor.map(lambda _:reserve(run_id,attempt,sha,token,verified=True),range(2)))
    if sorted(results)!=sorted(["RESERVATION_CREATED_NO_WRITE_AUTHORIZATION",
                                "BLOCKED_ALREADY_RESERVED_OR_INVALID"]):
        return "BLOCKED_UNEXPECTED_CONCURRENCY_RESULT:"+",".join(sorted(results))
    return "ONE_ATOMIC_REF_CREATED_SECOND_BLOCKED_NO_DRAFT_WRITE"

if __name__=="__main__":
    result=probe(int(os.environ["TARGET_RUN_ID"]),int(os.environ["TARGET_ATTEMPT"]),
                 os.environ["TARGET_SHA"],os.environ["GH_TOKEN"])
    print(result)
    sys.exit(0 if result=="ONE_ATOMIC_REF_CREATED_SECOND_BLOCKED_NO_DRAFT_WRITE" else 1)
