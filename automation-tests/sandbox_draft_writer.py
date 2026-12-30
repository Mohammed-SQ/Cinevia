"""Narrow sandbox-only Draft PR writer; no merge, deploy, or arbitrary repair.

This module is NOT invoked by the current workflow. It must be enabled only
after the manual environment gate, live evidence review and atomic reservation.
"""
import json
import urllib.request
import urllib.error
from fixture_approval_gate import EXPECTED_PATH, EXPECTED_BROKEN, EXPECTED_FIXED
from fixture_attempt_log_reader import BASE

HEAD="automation/self-healing-fixture-draft"
TARGET="automation-sandbox"

def plan(path,before,after,base):
    if (path,before,after,base)!=(EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED,TARGET):
        return "BLOCKED_UNAPPROVED_CHANGE"
    return "SANDBOX_FIXTURE_ONLY"

def create_draft(token, reserved, path, before, after, base, *, api=None):
    if reserved!="RESERVATION_CREATED_NO_WRITE_AUTHORIZATION":
        return "BLOCKED_NO_ATOMIC_RESERVATION"
    if plan(path,before,after,base)!="SANDBOX_FIXTURE_ONLY":
        return "BLOCKED_UNAPPROVED_CHANGE"
    if not token:
        return "BLOCKED_NO_TOKEN"
    # Caller must supply a separately verified, fail-closed API adapter.
    # Do not assume a successful reservation authorizes a writer.
    if api is None:
        return "BLOCKED_WRITER_NOT_ENABLED"
    try:
        result=api(token,HEAD,TARGET,path,before,after)
    except Exception:
        return "BLOCKED_WRITER_ERROR"
    if not isinstance(result,dict) or result.get("draft") is not True or result.get("base",{}).get("ref")!=TARGET:
        return "BLOCKED_UNVERIFIED_DRAFT"
    return "SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW"
