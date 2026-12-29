"""Compose detection and approval decisions without GitHub writes."""
from proposal_handoff_gate import decide
from fixture_approval_gate import decision

def evaluate(run_id, run, jobs, request, root_cause_verified=False, explicit_repair_approval=False):
    handoff = decide(run_id, run, jobs, root_cause_verified, explicit_repair_approval)
    if handoff != "MANUAL_REVIEW_REQUIRED":
        return "BLOCKED_HANDOFF:" + handoff
    fixture = decision(request)
    if fixture != "SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW":
        return "BLOCKED_FIXTURE:" + fixture
    # Never grants a write. The production repair workflow is intentionally disconnected.
    return "REVIEW_ONLY_NO_WRITE"
