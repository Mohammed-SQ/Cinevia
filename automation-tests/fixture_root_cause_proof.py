"""Prove a specific sandbox fixture failure from structured, trusted inputs.

This is NOT a general-purpose CI root-cause analyzer. No network or writes.
"""
from fixture_approval_gate import EXPECTED_BROKEN, EXPECTED_FIXED, EXPECTED_PATH
from ci_failure_draft_gate import inspect

def prove(run, jobs, path, source, observed, expected, proposed):
    if inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_CI_METADATA"
    if path != EXPECTED_PATH or source != EXPECTED_BROKEN or proposed != EXPECTED_FIXED:
        return "BLOCKED_SOURCE_MISMATCH"
    if type(observed) is not int or type(expected) is not int:
        return "BLOCKED_UNVERIFIED_RESULT"
    if (observed, expected) != (-1, 5):
        return "BLOCKED_UNVERIFIED_RESULT"
    # This proves only the known toy fixture mismatch, not arbitrary CI failures.
    return "KNOWN_FIXTURE_PROOF_FOR_REVIEW_ONLY"
