"""Fail-closed final E2E plan for a NEW sandbox failure.
No GitHub writes: the writer must be independently enabled after approval.
"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Evidence:
    failed_run_verified: bool
    human_approved: bool
    exact_patch_verified: bool
    atomic_reservation_created: bool
    duplicate_draft_found: bool
    sandbox_only: bool

def decide(e):
    if not isinstance(e,Evidence): return "BLOCKED_INVALID_EVIDENCE"
    if not e.failed_run_verified: return "BLOCKED_UNVERIFIED_FAILURE"
    if not e.human_approved: return "BLOCKED_NO_APPROVAL"
    if not e.sandbox_only: return "BLOCKED_NON_SANDBOX_TARGET"
    if not e.exact_patch_verified: return "BLOCKED_UNVERIFIED_PATCH"
    if e.duplicate_draft_found: return "REUSE_EXISTING_DRAFT_NO_WRITE"
    if not e.atomic_reservation_created: return "BLOCKED_NO_RESERVATION"
    return "ELIGIBLE_FOR_SEPARATELY_APPROVED_DRAFT_WRITER"
