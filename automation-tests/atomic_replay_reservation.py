"""Durable single-use reservation primitive, NOT connected to live workflow.

GitHub create-ref is the atomic arbiter. No check-then-create race. A caller
must independently verify dispatch identity, run/attempt, evidence, and scope.
Reservation alone NEVER authorizes repair, PR creation, merge, or deployment.
"""
import json
import re
import urllib.error
import urllib.request
from fixture_attempt_log_reader import BASE

def reservation_ref(run_id, attempt):
    if (type(run_id) is not int or type(attempt) is not int
            or run_id <= 0 or attempt <= 0):
        raise ValueError("BLOCKED_INVALID_TARGET")
    return f"refs/heads/automation-approval-used/{run_id}-{attempt}"

def reserve(run_id, attempt, sha, token, *, verified=False, opener=None):
    if verified is not True:
        return "BLOCKED_UNVERIFIED_CONTEXT"
    try:
        ref = reservation_ref(run_id, attempt)
    except ValueError:
        return "BLOCKED_INVALID_TARGET"
    if not isinstance(sha, str) or re.fullmatch(r"[0-9a-f]{40}", sha) is None:
        return "BLOCKED_INVALID_SHA"
    if not isinstance(token, str) or not token:
        return "BLOCKED_NO_TOKEN"
    payload = json.dumps({"ref": ref, "sha": sha}).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/git/refs", data=payload, method="POST",
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    try:
        open_fn = opener or urllib.request.urlopen
        with open_fn(req, timeout=20) as response:
            if response.status != 201:
                return "BLOCKED_UNEXPECTED_RESPONSE"
            result = json.load(response)
        if not isinstance(result, dict) or result.get("ref") != ref:
            return "BLOCKED_UNVERIFIED_RESERVATION"
    except urllib.error.HTTPError as exc:
        # 422 can be duplicate or validation error. Both block.
        if exc.code == 422:
            return "BLOCKED_ALREADY_RESERVED_OR_INVALID"
        return "BLOCKED_RESERVATION_API_ERROR"
    except Exception:
        return "BLOCKED_RESERVATION_API_ERROR"
    return "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION"
