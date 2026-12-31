"""One-time isolated GitHub create-ref contention probe.

Not a production replay reservation or authorization to create Draft PRs.
Requires a human-approved environment in the calling workflow.
"""
import concurrent.futures
import os
import re
import sys
from atomic_replay_reservation import reserve
from target_run_attestation import fetch_json, assess_sandbox_fixture

def probe(run_id,attempt,sha,token):
    if os.getenv("GITHUB_REPOSITORY")!="Mohammed-SQ/Cinevia":
        return "BLOCKED_REPOSITORY"
    if os.getenv("GITHUB_REF")!="refs/heads/automation-controller":
        return "BLOCKED_REF"
    if os.getenv("GITHUB_ACTOR")!="Mohammed-SQ":
        return "BLOCKED_ACTOR"
    if os.getenv("SANDBOX_APPROVAL_CONFIRMED")!="PROBE_ATOMIC_REF_ONCE":
        return "BLOCKED_CONFIRMATION"
    if run_id != 49921217848 or attempt != 1:
        return "BLOCKED_OUTSIDE_FIXED_SANDBOX_FIXTURE"
    if not isinstance(sha,str) or re.fullmatch(r"[0-9a-f]{40}",sha) is None or not token:
        return "BLOCKED_INPUT"
    # Re-attest with the write job token immediately before attempting create-ref.
    try:
        run=fetch_json(f"/actions/runs/{run_id}",token)
        observed=fetch_json(f"/actions/runs/{run_id}/attempts/{attempt}",token)
        if (run.get("run_attempt")!=attempt or run.get("head_sha")!=sha
            or assess_sandbox_fixture(run,observed,run_id)!="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE"):
            return "BLOCKED_WRITE_TIME_ATTESTATION"
    except Exception:
        return "BLOCKED_WRITE_TIME_API_ERROR"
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
