"""One-time isolated GitHub create-ref contention probe.

Not a production replay reservation or authorization to create Draft PRs.
Requires a human-approved environment in the calling workflow.
"""
import concurrent.futures
import json
import urllib.request
import urllib.error
import os
import re
import sys
from atomic_replay_reservation import reservation_ref
from target_run_attestation import fetch_json, assess_sandbox_fixture

def create_probe_ref(run_id, attempt, sha, token):
    # Never consume the actual replay reservation marker in a probe.
    ref = reservation_ref(run_id, attempt).replace(
        "refs/heads/automation-approval-used/",
        "refs/heads/automation-atomic-probe/")
    payload = json.dumps({"ref":ref,"sha":sha}).encode()
    request = urllib.request.Request(
        "https://api.github.com/repos/Mohammed-SQ/Cinevia/git/refs",
        data=payload, method="POST",
        headers={"Authorization":"Bearer "+token,
                 "Accept":"application/vnd.github+json",
                 "Content-Type":"application/json",
                 "X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.urlopen(request,timeout=20) as response:
            body=json.load(response)
            if response.status==201 and body.get("ref")==ref:
                return "PROBE_REF_CREATED"
            return "BLOCKED_UNEXPECTED_CREATE_RESPONSE"
    except urllib.error.HTTPError as exc:
        return "PROBE_REF_ALREADY_EXISTS_OR_INVALID" if exc.code==422 else "BLOCKED_CREATE_ERROR"
    except Exception:
        return "BLOCKED_CREATE_ERROR"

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
        results=list(executor.map(lambda _:create_probe_ref(run_id,attempt,sha,token),range(2)))
    if sorted(results)!=sorted(["PROBE_REF_CREATED",
                                "PROBE_REF_ALREADY_EXISTS_OR_INVALID"]):
        return "BLOCKED_UNEXPECTED_CONCURRENCY_RESULT:"+",".join(sorted(results))
    return "ONE_ISOLATED_PROBE_REF_CREATED_SECOND_BLOCKED"

if __name__=="__main__":
    result=probe(int(os.environ["TARGET_RUN_ID"]),int(os.environ["TARGET_ATTEMPT"]),
                 os.environ["TARGET_SHA"],os.environ["GH_TOKEN"])
    print(result)
    sys.exit(0 if result=="ONE_ISOLATED_PROBE_REF_CREATED_SECOND_BLOCKED" else 1)
