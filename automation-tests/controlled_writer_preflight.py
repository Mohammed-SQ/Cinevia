"""No-write preflight for a future, narrowly scoped sandbox Draft PR writer.

The check is deliberately not a write authorization: a separate guarded workflow
must enforce concurrency, idempotency, and revalidation at write time.
"""
from dataclasses import dataclass
from fixture_approval_gate import decision, CONFIRMATION

@dataclass(frozen=True)
class Context:
    event: str
    actor: str
    ref: str
    confirmation: str
    run_id: int
    attempt: int
    expected_run_id: int
    expected_attempt: int
    proposed_head: str
    expected_head: str
    lock_acquired: bool
    existing_branch: bool
    existing_open_pr: bool
    prior_proposal: bool

def preflight(ctx, request, evidence_result):
    if (ctx.event != "workflow_dispatch" or ctx.actor != "Mohammed-SQ" or
            ctx.ref != "refs/heads/automation-sandbox" or
            ctx.confirmation != CONFIRMATION):
        return "BLOCKED_CONTEXT_OR_APPROVAL"
    if (type(ctx.run_id) is not int or type(ctx.attempt) is not int or
            ctx.run_id <= 0 or ctx.attempt <= 0 or
            ctx.run_id != ctx.expected_run_id or ctx.attempt != ctx.expected_attempt):
        return "BLOCKED_ATTEMPT"
    if not ctx.lock_acquired:
        return "BLOCKED_NO_EXCLUSIVE_LOCK"
    if ctx.proposed_head != ctx.expected_head or not ctx.proposed_head.startswith("automation/"):
        return "BLOCKED_HEAD"
    if ctx.existing_branch or ctx.existing_open_pr or ctx.prior_proposal:
        return "BLOCKED_EXISTING_PROPOSAL"
    if evidence_result != "DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE":
        return "BLOCKED_EVIDENCE"
    if decision(request) != "SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW":
        return "BLOCKED_FIXTURE_APPROVAL"
    return "PREFLIGHT_PASSED_REVIEW_ONLY_NO_WRITE"
