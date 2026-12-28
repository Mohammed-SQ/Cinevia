"""Read-only CI failure eligibility gate. Never proposes a write for unknown failures."""
import argparse
import json
import os
import urllib.request

REPO = "Mohammed-SQ/Cinevia"
ALLOWED_WORKFLOW = "CINEVIA Isolated CI Recovery Integration"
ALLOWED_JOB = "simulated-ci-recovery"
ALLOWED_BRANCH = "automation-sandbox"

def inspect(run, jobs):
    if (run.get("repository", {}).get("full_name") != REPO
            or run.get("head_branch") != ALLOWED_BRANCH
            or run.get("status") != "completed"
            or run.get("conclusion") != "failure"
            or run.get("name") != ALLOWED_WORKFLOW
            or run.get("event") not in ("push", "workflow_dispatch")):
        return "MANUAL_REVIEW"
    failed = [j for j in jobs if j.get("conclusion") == "failure"]
    if len(failed) != 1 or failed[0].get("name") != ALLOWED_JOB:
        return "MANUAL_REVIEW"
    return "SANDBOX_REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True, type=int)
    args = parser.parse_args()
    if args.run_id <= 0:
        raise SystemExit("Invalid run ID")
    token = os.environ["GH_TOKEN"]
    def get(path):
        request = urllib.request.Request(
            "https://api.github.com/repos/" + REPO + path,
            headers={"Authorization": "Bearer " + token,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    run = get("/actions/runs/" + str(args.run_id))
    jobs = get("/actions/runs/" + str(args.run_id) + "/jobs?per_page=100")
    if jobs.get("total_count", 0) > 100:
        raise SystemExit("BLOCKED: job list truncated")
    result = inspect(run, jobs.get("jobs", []))
    print("CI_FAILURE_GATE:", result)
    print("No branch, PR, issue, or file created. Human approval still required.")

if __name__ == "__main__":
    main()
