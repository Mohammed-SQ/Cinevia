"""Read-only, attempt-bound GitHub Actions fixture log inspector.

No writes, no repair authorization. Reject unexpected metadata and ambiguous logs.
"""
import argparse
import json
import os
import urllib.request
import urllib.parse
import urllib.error
from fixture_ci_evidence import parse_evidence
from ci_failure_draft_gate import inspect, REPO

BASE = "https://api.github.com/repos/" + REPO
MAX_BYTES = 2_000_000

def select_evidence(run, jobs, log_text, attempt, requested_attempt):
    if type(attempt) is not int or attempt < 1 or attempt != requested_attempt:
        return "BLOCKED_ATTEMPT_MISMATCH"
    if inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_CI_METADATA"
    evidence = parse_evidence(log_text)
    return "FIXTURE_EVIDENCE_FOR_REVIEW_ONLY" if evidence == (-1, 5) else "BLOCKED_MISSING_OR_AMBIGUOUS_EVIDENCE"

def fetch_json(path, token):
    req = urllib.request.Request(BASE + path, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def validate_download_url(url):
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    allowed = ("results-receiver.actions.githubusercontent.com",
               "objects.githubusercontent.com",
               "productionresultssa3.blob.core.windows.net",
               "productionresultssa31.blob.core.windows.net")
    if (parsed.scheme != "https" or host not in allowed or
            parsed.username or parsed.password or parsed.port not in (None, 443) or
            parsed.fragment):
        raise ValueError("BLOCKED_UNTRUSTED_LOG_REDIRECT")
    return url

def fetch_job_log(job_id, token):
    api = BASE + "/actions/jobs/" + str(job_id) + "/logs"
    req = urllib.request.Request(api, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(req, timeout=20)
        raise ValueError("BLOCKED_UNEXPECTED_LOG_RESPONSE")
    except urllib.error.HTTPError as exc:
        if exc.code != 302:
            raise ValueError("BLOCKED_LOG_API_HTTP_" + str(exc.code)) from None
        location = exc.headers.get("Location")
        if not location:
            raise ValueError("BLOCKED_MISSING_LOG_REDIRECT")
    # Log only the hostname, never the signed URL, path, query or credentials.
    redirect_host = urllib.parse.urlsplit(location).hostname or "<missing>"
    print("LOG_REDIRECT_HOST:", redirect_host, flush=True)
    download = validate_download_url(location)
    # Never attach GitHub credentials to the signed download URL.
    # Refuse a second redirect; never follow a new destination implicitly.
    with opener.open(urllib.request.Request(download), timeout=20) as response:
        if response.status != 200 or response.geturl() != download:
            raise ValueError("BLOCKED_DOWNLOAD_RESPONSE")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Job log exceeds limit")
    return raw.decode("utf-8", errors="strict")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--attempt", type=int, required=True)
    args = p.parse_args()
    if args.run_id <= 0 or args.attempt <= 0:
        raise SystemExit("Invalid run or attempt")
    token = os.environ["GH_TOKEN"]
    run = fetch_json("/actions/runs/" + str(args.run_id), token)
    attempt = run.get("run_attempt")
    payload = fetch_json(f"/actions/runs/{args.run_id}/attempts/{args.attempt}/jobs?per_page=100",token)
    jobs = payload.get("jobs",[])
    if payload.get("total_count") != len(jobs) or len(jobs) != 1:
        raise SystemExit("BLOCKED_INCOMPLETE_JOBS")
    job_id = jobs[0].get("id")
    if type(job_id) is not int or job_id <= 0:
        raise SystemExit("BLOCKED_INVALID_JOB")
    if attempt != args.attempt or inspect(run,jobs) != "SANDBOX_REVIEW_REQUIRED":
        print("FIXTURE_LOG_GATE: BLOCKED_CI_METADATA_OR_ATTEMPT")
        return
    # Fetch only the exact failed job in the requested attempt.
    log_text = fetch_job_log(job_id,token)
    print("FIXTURE_LOG_GATE:",select_evidence(run,jobs,log_text,attempt,args.attempt))
    print("Read-only evidence inspection; no repair or PR authorized.")

if __name__=="__main__":
    main()
