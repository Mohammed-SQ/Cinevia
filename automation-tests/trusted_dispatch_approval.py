"""No-write dispatch approval context validation.

GitHub event identity must come from the runner environment, never user input.
This does not establish replay protection or authorize a writer.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Dispatch:
    repository: str
    actor: str
    triggering_actor: str
    event_name: str
    ref: str
    workflow_ref: str
    target_run_id: int
    target_attempt: int
    approved_run_id: int
    approved_attempt: int
    confirmation: str

def verify(d):
    if (d.repository!="Mohammed-SQ/Cinevia" or d.actor!="Mohammed-SQ"
            or d.triggering_actor!="Mohammed-SQ"
            or d.event_name!="workflow_dispatch"
            or d.ref!="refs/heads/automation-controller"
            or not isinstance(d.workflow_ref,str)
            or not d.workflow_ref.startswith("Mohammed-SQ/Cinevia/.github/workflows/sandbox-concurrency-guard.yml@refs/heads/automation-controller")):
        return "BLOCKED_UNTRUSTED_DISPATCH_CONTEXT"
    values=(d.target_run_id,d.target_attempt,d.approved_run_id,d.approved_attempt)
    if any(type(v) is not int or v<=0 for v in values):
        return "BLOCKED_INVALID_ATTEMPT"
    if (d.target_run_id!=d.approved_run_id or
            d.target_attempt!=d.approved_attempt):
        return "BLOCKED_APPROVAL_ATTEMPT_MISMATCH"
    if d.confirmation!="CREATE_SANDBOX_DRAFT":
        return "BLOCKED_EXPLICIT_APPROVAL_REQUIRED"
    return "TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE"
