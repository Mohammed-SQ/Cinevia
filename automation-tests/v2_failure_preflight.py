"""Fail-closed preflight for isolated V2 failure evidence.

The V2 run is NOT a valid repair signal unless the fixture exists at the
failed run's exact commit. A missing file must not authorize a writer.
"""
import base64
import re

REPO="Mohammed-SQ/Cinevia"
WORKFLOW=".github/workflows/self-healing-e2e-fixture-v2.yml"
FIXTURE="automation-tests/self_healing_e2e_fixture_case2.py"
EXPECTED="def multiply(a, b):\n    return a * b\n"

def verify(run, fixture_response):
    if not isinstance(run,dict):
        return "BLOCKED_RUN"
    if (run.get("repository",{}).get("full_name")!=REPO
        or run.get("path")!=WORKFLOW
        or run.get("name")!="CINEVIA Isolated E2E Fixture V2"
        or run.get("head_branch")!="automation-sandbox"
        or run.get("event")!="workflow_dispatch"
        or run.get("status")!="completed"
        or run.get("conclusion")!="failure"
        or not re.fullmatch(r"[0-9a-f]{40}",str(run.get("head_sha","")))):
        return "BLOCKED_RUN"
    if not isinstance(fixture_response,dict):
        return "BLOCKED_MISSING_FIXTURE_AT_FAILED_SHA"
    try:
        content=base64.b64decode(fixture_response["content"],validate=False).decode()
    except Exception:
        return "BLOCKED_MALFORMED_FIXTURE"
    if content.strip()!=EXPECTED.strip():
        return "BLOCKED_WRONG_FIXTURE"
    return "FIXTURE_PRESENT_BUT_FAILURE_REASON_STILL_REQUIRES_LOG_VERIFICATION"
