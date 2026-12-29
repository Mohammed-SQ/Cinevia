"""Pure, no-write idempotency decision for a future sandbox Draft PR writer.

A caller-supplied lock flag is NOT proof of a real lock. A future writer must
enforce GitHub Actions concurrency and check remote state immediately before writes.
"""
from dataclasses import dataclass
from controlled_writer_preflight import preflight

@dataclass(frozen=True)
class Snapshot:
    target_run_id: int
    attempt: int
    expected_head: str
    workflow_concurrency_group: str
    expected_concurrency_group: str
    branch_exists: bool
    open_pr_exists: bool
    closed_pr_exists: bool
    remote_state_complete: bool
    approval_run_id: int
    approval_attempt: int

def decide(ctx, request, evidence_result, state):
    if (type(state.target_run_id) is not int or type(state.attempt) is not int
            or state.target_run_id <= 0 or state.attempt <= 0
            or state.target_run_id != ctx.run_id or state.attempt != ctx.attempt
            or state.approval_run_id != ctx.run_id
            or state.approval_attempt != ctx.attempt):
        return "BLOCKED_APPROVAL_NOT_BOUND_TO_ATTEMPT"
    if (not state.workflow_concurrency_group or
            state.workflow_concurrency_group != state.expected_concurrency_group or
            state.expected_concurrency_group != f"sandbox-draft-{ctx.run_id}-{ctx.attempt}"):
        return "BLOCKED_CONCURRENCY_GROUP"
    if not state.remote_state_complete:
        return "BLOCKED_INCOMPLETE_REMOTE_STATE"
    if state.expected_head != ctx.expected_head or state.expected_head != ctx.proposed_head:
        return "BLOCKED_HEAD_MISMATCH"
    if state.branch_exists or state.open_pr_exists or state.closed_pr_exists:
        return "BLOCKED_ALREADY_PROPOSED"
    result = preflight(ctx, request, evidence_result)
    if result != "PREFLIGHT_PASSED_REVIEW_ONLY_NO_WRITE":
        return result
    return "IDEMPOTENCY_PREVIEW_REVIEW_ONLY_NO_WRITE"
