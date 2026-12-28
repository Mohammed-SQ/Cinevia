"""Read-only GitHub Actions failure eligibility adapter. No repair or write permissions."""
import json
import os
import sys
import urllib.request
from pathlib import Path

REPO = "Mohammed-SQ/Cinevia"
ALLOWED_WORKFLOW = "CINEVIA Isolated CI Recovery Integration"
ALLOWED_JOB = "simulated-ci-recovery"
ALLOWED_STEP = "Reproduce known failure in temporary workspace"
ALLOWED_REF = "test/self-healing-local-fixture"


def fetch_json(path, token):
    req = urllib.request.Request(
        "https://api.github.com/repos/" + REPO + "/" + path,
        headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def inspect(run, jobs):
    if not isinstance(run, dict) or not isinstance(jobs, dict):
        return "BLOCKED: malformed response"
    if run.get("repository", {}).get("full_name") != REPO:
        return "BLOCKED: repository mismatch"
    if run.get("name") != ALLOWED_WORKFLOW or run.get("head_branch") != ALLOWED_REF:
        return "BLOCKED: workflow or branch not allowlisted"
    if run.get("status") != "completed" or run.get("conclusion") != "failure":
        return "BLOCKED: run is not a completed failure"
    if jobs.get("total_count") != 1 or len(jobs.get("jobs", [])) != 1:
        return "BLOCKED: ambiguous jobs"
    job = jobs["jobs"][0]
    if job.get("name") != ALLOWED_JOB or job.get("conclusion") != "failure":
        return "BLOCKED: unexpected job"
    steps = [s for s in job.get("steps", []) if s.get("conclusion") == "failure"]
    if len(steps) != 1 or steps[0].get("name") != ALLOWED_STEP:
        return "BLOCKED: unknown failed step"
    # GitHub job metadata does not prove the fixture's root cause or user approval.
    return "MANUAL_REVIEW: metadata matches fixture, root cause and approval unverified"


def main():
    run_id = os.environ.get("TARGET_RUN_ID", "")
    if not run_id.isdecimal() or int(run_id) <= 0:
        raise SystemExit("TARGET_RUN_ID must be a positive numeric GitHub Actions run ID")
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN missing")
    run = fetch_json("actions/runs/" + run_id, token)
    attempt = run.get("run_attempt")
    if type(attempt) is not int or attempt <= 0:
        raise SystemExit("Invalid run attempt")
    jobs = fetch_json(f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100", token)
    print(inspect(run, jobs))
    print("Eligible automatic repairs: 0")
    print("No changes, issues, PRs, or deployments created.")


if __name__ == "__main__":
    main()
