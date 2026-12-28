"""Fail-closed, read-only detection-to-proposal handoff."""
import argparse
import json
import os
import urllib.request
from ci_failure_draft_gate import inspect, REPO

HISTORICAL_RUN = 49921217848

def decide(run_id, run, jobs, root_cause_verified=False, explicit_approval=False):
    if run_id != HISTORICAL_RUN or inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_UNKNOWN_FAILURE"
    if not root_cause_verified:
        return "BLOCKED_ROOT_CAUSE_UNVERIFIED"
    if not explicit_approval:
        return "BLOCKED_APPROVAL_REQUIRED"
    return "MANUAL_REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True, type=int)
    args = parser.parse_args()
    if args.run_id <= 0:
        raise SystemExit("Invalid run ID")
    token = os.environ["GH_TOKEN"]
    def get(path):
        req = urllib.request.Request(
            "https://api.github.com/repos/" + REPO + path,
            headers={"Authorization": "Bearer " + token,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.load(response)
    run = get("/actions/runs/" + str(args.run_id))
    attempt = run.get("run_attempt")
    if type(attempt) is not int or attempt <= 0:
        raise SystemExit("Invalid attempt metadata")
    payload = get(f"/actions/runs/{args.run_id}/attempts/{attempt}/jobs?per_page=100")
    jobs = payload.get("jobs", [])
    if payload.get("total_count") != len(jobs):
        print("PROPOSAL_HANDOFF: BLOCKED_INCOMPLETE_JOBS")
    else:
        print("PROPOSAL_HANDOFF:", decide(args.run_id, run, jobs))
    print("Root cause and explicit approval unverified. No branch, PR, issue, or repair created.")

if __name__ == "__main__":
    main()
