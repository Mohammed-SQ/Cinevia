"""Read-only composition of known fixture evidence and explicit approval.

No GitHub writes. PR82 test-branch evidence cannot authorize sandbox repair.
"""
from fixture_ci_evidence import parse_evidence
from fixture_approval_gate import decision
from ci_failure_draft_gate import inspect

def evaluate(run, jobs, log_text, request, run_attempt, expected_attempt):
    if type(run_attempt) is not int or run_attempt < 1 or run_attempt != expected_attempt:
        return "BLOCKED_ATTEMPT"
    if inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_CI_CONTEXT"
    if parse_evidence(log_text) != (-1, 5):
        return "BLOCKED_EVIDENCE"
    approval = decision(request)
    if approval != "SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW":
        return "BLOCKED_APPROVAL:" + approval
    return "MANUAL_REVIEW_ONLY_NO_WRITE"
