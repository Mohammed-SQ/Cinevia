"""Read-only CI failure classifier. A match requires human review, never repair."""
import argparse
import json
import os
import urllib.request

REPO = "Mohammed-SQ/Cinevia"
ALLOWED_WORKFLOW = "CINEVIA Self-Healing Test"
ALLOWED_WORKFLOW_PATH = ".github/workflows/self-healing-test.yml"
ALLOWED_JOB = "repair-test"
ALLOWED_FAILED_STEP = "Run self-healing test"
ALLOWED_BRANCH = "automation-sandbox"

def inspect(run, jobs):
    if (run.get("repository", {}).get("full_name") != REPO
            or run.get("head_branch") != ALLOWED_BRANCH
            or run.get("status") != "completed"
            or run.get("conclusion") != "failure"
            or run.get("name") != ALLOWED_WORKFLOW
            or run.get("path") != ALLOWED_WORKFLOW_PATH
            or run.get("event") not in ("push", "workflow_dispatch")):
        return "MANUAL_REVIEW"
    if len(jobs) != 1:
        return "MANUAL_REVIEW"
    job = jobs[0]
    failed_steps = [s for s in job.get("steps", []) if s.get("conclusion") == "failure"]
    if (job.get("name") != ALLOWED_JOB or job.get("conclusion") != "failure"
            or job.get("status") != "completed"
            or len(failed_steps) != 1
            or failed_steps[0].get("name") != ALLOWED_FAILED_STEP):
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
    if jobs.get("total_count", 0) != len(jobs.get("jobs", [])):
        raise SystemExit("BLOCKED: incomplete job list")
    result = inspect(run, jobs.get("jobs", []))
    print("CI_FAILURE_GATE:", result)
    print("Read-only classification. Root cause unverified; no repair authorized.")
    print("No branch, PR, issue, or file created.")

if __name__ == "__main__":
    main()
