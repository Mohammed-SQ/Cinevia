"""No-write composition of attempt-bound evidence, approval, and remote state.

Approval must be supplied explicitly for the exact run/attempt. No implicit approval.
Remote checks are snapshots, not atomic write authorization.
"""
from live_draft_readiness import evaluate_live
from live_remote_state import inspect_remote

def review(run_id, attempt, approved_run_id, approved_attempt, approved, token):
    if (type(run_id) is not int or type(attempt) is not int or
            run_id <= 0 or attempt <= 0):
        return "BLOCKED_TARGET"
    if (type(approved_run_id) is not int or type(approved_attempt) is not int
            or approved_run_id != run_id or approved_attempt != attempt
            or approved is not True):
        return "BLOCKED_EXPLICIT_ATTEMPT_APPROVAL"
    evidence = evaluate_live(run_id, attempt, token, approved=True)
    if evidence != "DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE":
        return "BLOCKED_LIVE_EVIDENCE:" + evidence
    remote = inspect_remote(token)
    if remote != "REMOTE_STATE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_REMOTE_STATE:" + remote
    return "ATTEMPT_BOUND_REMOTE_REVIEW_ONLY_NO_WRITE"
