"""Read-only live evidence -> controlled Draft readiness. No GitHub writes."""
import argparse
import os
from fixture_attempt_log_reader import fetch_json, fetch_job_log
from fixture_approval_gate import Request, EXPECTED_PATH, EXPECTED_BROKEN, EXPECTED_FIXED
from controlled_draft_preview import preview
from live_pr_dedup import check_open_proposals

def evaluate_live(run_id, attempt, token, approved=False):
    if type(run_id) is not int or run_id <= 0 or type(attempt) is not int or attempt <= 0:
        return "BLOCKED_INVALID_TARGET"
    run = fetch_json(f"/actions/runs/{run_id}", token)
    if run.get("run_attempt") != attempt:
        return "BLOCKED_ATTEMPT"
    payload = fetch_json(f"/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100", token)
    jobs = payload.get("jobs", [])
    if payload.get("total_count") != 1 or len(jobs) != 1:
        return "BLOCKED_INCOMPLETE_JOBS"
    job = jobs[0]
    if job.get("conclusion") != "failure" or type(job.get("id")) is not int:
        return "BLOCKED_JOB"
    # Check CI metadata BEFORE downloading untrusted logs.
    from ci_failure_draft_gate import inspect
    if inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_CI_CONTEXT"
    dedup = check_open_proposals(token)
    if dedup != "NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY":
        return "BLOCKED_PR_DEDUP:" + dedup
    log_text = fetch_job_log(job["id"], token)
    request = Request(repo="Mohammed-SQ/Cinevia", branch="automation-sandbox",
                      actor="Mohammed-SQ", event="workflow_dispatch",
                      confirmation="CREATE_SANDBOX_DRAFT" if approved else "",
                      target_path=EXPECTED_PATH, before=EXPECTED_BROKEN,
                      after=EXPECTED_FIXED, already_proposed=False)
    # Read-only check is not race-free; a future writer must recheck atomically.
    return preview(run, jobs, log_text, request, attempt, attempt)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--attempt", type=int, required=True)
    args = p.parse_args()
    print("LIVE_DRAFT_READINESS:", evaluate_live(args.run_id,args.attempt,os.environ["GH_TOKEN"]))
    print("No writes, no repair authorization.")
if __name__ == "__main__":
    main()
