"""Single read-only five-gate preflight for a NEW sandbox E2E attempt.

This is not an approval token or write authorization. The caller must verify
live evidence and perform a separate, reviewed, one-time write transaction.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Inputs:
    failure_attested: bool
    independent_approval: bool
    exact_sandbox_patch: bool
    atomic_reservation_verified: bool
    draft_scope_verified: bool
    duplicate_found: bool = False
    production_write_requested: bool = False

def evaluate(e):
    if not isinstance(e, Inputs):
        return "BLOCKED_INVALID_INPUT"
    if not e.failure_attested:
        return "BLOCKED_FAILURE"
    if not e.independent_approval:
        return "BLOCKED_APPROVAL"
    if not e.exact_sandbox_patch or e.production_write_requested:
        return "BLOCKED_SCOPE"
    if e.duplicate_found:
        return "REUSE_DRAFT_NO_WRITE"
    if not e.atomic_reservation_verified:
        return "BLOCKED_RESERVATION"
    if not e.draft_scope_verified:
        return "BLOCKED_DRAFT_SCOPE"
    return "PREFLIGHT_PASSED_SEPARATE_WRITE_REVIEW_REQUIRED"
