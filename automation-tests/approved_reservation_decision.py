"""Fail-closed atomic reservation decision after an approved sandbox review.

Existing verified Draft PRs are reused, never reserved or duplicated.
Only a separate reviewed write-capable workflow may perform create-ref.
"""
from atomic_replay_reservation import reservation_ref

def decide(handoff_result, run_id, attempt, existing_ref):
    if handoff_result != "APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_UNVERIFIED_APPROVAL"
    try:
        ref = reservation_ref(run_id, attempt)
    except ValueError:
        return "BLOCKED_INVALID_TARGET"
    if existing_ref is None:
        return "BLOCKED_UNKNOWN_REMOTE_RESERVATION_STATE"
    if existing_ref == ref:
        return "BLOCKED_ALREADY_RESERVED"
    if existing_ref is not False:
        return "BLOCKED_AMBIGUOUS_REMOTE_STATE"
    return "EXISTING_DRAFT_REUSED_RESERVATION_NOT_NEEDED_NO_WRITE"
