"""Approved sandbox-only fresh failure -> reservation -> repair Draft transaction.

This script is only invoked after GitHub environment approval. No production
branch mutation, automatic merge, or deployment. Ambiguous writes fail closed.
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = "https://api.github.com/repos/Mohammed-SQ/Cinevia"
BASE = "automation-sandbox"
FIXTURE = "automation-tests/self_healing_e2e_fixture_case2.py"
BROKEN = '"""Sandbox-only intentionally broken arithmetic fixture for a real assertion failure."""\ndef multiply(a, b):\n    return a + b\n'
FIXED = '"""Sandbox-only intentionally broken arithmetic fixture for a real assertion failure."""\ndef multiply(a, b):\n    return a * b\n'
WORKFLOW = ".github/workflows/self-healing-e2e-fixture-v2.yml"

def api(method, path, token, payload=None):
    req = urllib.request.Request(ROOT + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)

def run(token, run_id, attempt, confirmation, client=api, clock=None):
    if (os.getenv("GITHUB_REPOSITORY") != "Mohammed-SQ/Cinevia"
        or os.getenv("GITHUB_REF") != "refs/heads/automation-controller"
        or os.getenv("GITHUB_ACTOR") != "Mohammed-SQ"
        or confirmation != "AUTHORIZE_SANDBOX_DRAFT_ONLY"):
        return "BLOCKED_CONTEXT_OR_APPROVAL"
    if client is api and os.getenv("GITHUB_ACTIONS") != "true":
        return "BLOCKED_NON_ACTIONS_CONTEXT"
    if not token or not re.fullmatch(r"[1-9][0-9]*", str(run_id)) or str(attempt) != "1":
        return "BLOCKED_INPUT"
    rid = int(run_id)
    try:
        evidence = client("GET", f"/actions/runs/{rid}", token)
        observed = client("GET", f"/actions/runs/{rid}/attempts/1", token)
        jobs = client("GET", f"/actions/runs/{rid}/attempts/1/jobs?per_page=100", token)
        # A fresh test must be generated after this writer was introduced.
        # Historical V2 evidence may be inspected but cannot authorize writes.
        created_at = evidence.get("created_at", "")
        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except (TypeError, ValueError, AttributeError):
            return "BLOCKED_MISSING_RUN_TIMESTAMP"
        now = clock() if clock is not None else datetime.now(timezone.utc)
        if created.tzinfo is None or not (now - timedelta(minutes=30) <= created <= now):
            return "BLOCKED_HISTORICAL_RUN"
        source_sha = evidence.get("head_sha")
        if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
            return "BLOCKED_INVALID_SOURCE_SHA"
        if (evidence.get("id") != rid or evidence.get("run_attempt") != 1
            or evidence.get("repository", {}).get("full_name") != "Mohammed-SQ/Cinevia"
            or evidence.get("head_branch") != BASE
            or evidence.get("path") != WORKFLOW
            or evidence.get("event") != "workflow_dispatch"
            or evidence.get("status") != "completed" or evidence.get("conclusion") != "failure"
            or observed.get("id") != rid or observed.get("run_attempt") != 1
            or observed.get("status") != "completed" or observed.get("conclusion") != "failure"):
            return "BLOCKED_ATTESTATION"
        items = jobs.get("jobs", [])
        if jobs.get("total_count") != 1 or len(items) != 1:
            return "BLOCKED_JOBS"
        failed = [s.get("name") for s in items[0].get("steps", [])
                  if s.get("conclusion") == "failure"]
        if (items[0].get("name") != "isolated-failure"
            or items[0].get("conclusion") != "failure"
            or failed != ["Verify real sandbox arithmetic assertion"]):
            return "BLOCKED_FAILURE_SCOPE"
        base = client("GET", "/branches/" + BASE, token)
        if base.get("commit", {}).get("sha") != source_sha:
            return "BLOCKED_BASE_MOVED"
        f = client("GET", "/contents/" + FIXTURE + "?ref=" + source_sha, token)
        if base64.b64decode(f["content"]).decode() != BROKEN:
            return "BLOCKED_FIXTURE"
        head = f"automation/self-healing-live-{rid}-1"
        existing = client("GET", "/pulls?state=open&per_page=100", token)
        if not isinstance(existing, list) or len(existing) >= 100:
            return "BLOCKED_PR_LOOKUP"
        if any(p.get("head", {}).get("ref") == head for p in existing):
            return "BLOCKED_EXISTING_DRAFT_REVIEW"
        # Never accept a stale or moved base immediately before the first write.
        latest_base = client("GET", "/branches/" + BASE, token)
        if latest_base.get("commit", {}).get("sha") != source_sha:
            return "BLOCKED_BASE_CHANGED_PREWRITE"
        # Atomic single-use reservation: only the first successful create-ref may continue.
        marker = f"refs/heads/automation-approval-used/{rid}-1"
        reserved = client("POST", "/git/refs", token, {"ref": marker, "sha": source_sha})
        if reserved.get("ref") != marker:
            return "BLOCKED_UNVERIFIED_RESERVATION"
        # After reservation, never retry automatically on any ambiguous result.
        created = client("POST", "/git/refs", token,
                         {"ref": "refs/heads/" + head, "sha": source_sha})
        if created.get("ref") != "refs/heads/" + head:
            return "BLOCKED_BRANCH_UNCERTAIN_MANUAL_REVIEW"
        changed = client("PUT", "/contents/" + FIXTURE, token, {
            "message": "fix: correct isolated sandbox multiplication fixture",
            "content": base64.b64encode(FIXED.encode()).decode(),
            "sha": f["sha"], "branch": head})
        if not changed.get("commit", {}).get("sha"):
            return "BLOCKED_PATCH_UNCERTAIN_MANUAL_REVIEW"
        # Verify the resulting repair branch has exactly the expected patch.
        comparison = client("GET", "/compare/" + BASE + "..." + head, token)
        files = comparison.get("files")
        if (not isinstance(files, list) or len(files) != 1
            or files[0].get("filename") != FIXTURE
            or files[0].get("status") != "modified"):
            return "BLOCKED_POSTWRITE_SCOPE_MANUAL_REVIEW"
        pr = client("POST", "/pulls", token, {
            "title": "[Sandbox only] Self-Healing fresh E2E repair " + str(rid),
            "head": head, "base": BASE, "draft": True,
            "body": "Human-approved isolated E2E proof only. No merge or deployment. Run: " + str(rid)})
        if (pr.get("draft") is True and pr.get("base", {}).get("ref") == BASE
            and pr.get("head", {}).get("ref") == head):
            return "NEW_SANDBOX_DRAFT_CREATED_NO_MERGE_NO_DEPLOY"
        return "BLOCKED_DRAFT_UNCERTAIN_MANUAL_REVIEW"
    except urllib.error.HTTPError as exc:
        return "BLOCKED_API_" + str(exc.code) + "_MANUAL_REVIEW"
    except Exception:
        return "BLOCKED_REMOTE_UNCERTAIN_MANUAL_REVIEW"

if __name__ == "__main__":
    result = run(os.getenv("GH_TOKEN", ""), os.getenv("RUN_ID", ""),
                 os.getenv("RUN_ATTEMPT", ""), os.getenv("E2E_APPROVAL", ""))
    print(result)
    sys.exit(0 if result == "NEW_SANDBOX_DRAFT_CREATED_NO_MERGE_NO_DEPLOY" else 1)
