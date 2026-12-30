"""Fail-closed, no-write replay and pre-write readiness decisions.

The ledger is an externally supplied snapshot, not a durable atomic store.
A future writer must implement an exclusive reservation and recheck state.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Approval:
    run_id: int
    attempt: int
    approval_id: str
    actor: str
    confirmation: str

@dataclass(frozen=True)
class State:
    ledger_complete: bool
    used_approval_ids: frozenset
    remote_state: str
    evidence_state: str
    concurrency_group: str
    lock_enforced: bool

def evaluate(approval, state):
    if (type(approval.run_id) is not int or approval.run_id <= 0
            or type(approval.attempt) is not int or approval.attempt <= 0
            or not isinstance(approval.approval_id,str) or not approval.approval_id
            or approval.actor != "Mohammed-SQ"
            or approval.confirmation != "CREATE_SANDBOX_DRAFT"):
        return "BLOCKED_INVALID_APPROVAL"
    if not state.ledger_complete or not isinstance(state.used_approval_ids,frozenset):
        return "BLOCKED_LEDGER_UNKNOWN"
    if approval.approval_id in state.used_approval_ids:
        return "BLOCKED_REPLAY"
    if (not state.lock_enforced or
            state.concurrency_group != f"sandbox-draft-{approval.run_id}-{approval.attempt}"):
        return "BLOCKED_CONCURRENCY_UNVERIFIED"
    if state.evidence_state != "DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE":
        return "BLOCKED_EVIDENCE"
    if state.remote_state != "REMOTE_STATE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_REMOTE_STATE"
    return "PREWRITE_PREVIEW_ONLY_NO_AUTHORIZATION"
