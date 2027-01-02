"""Sandbox-only transaction coordinator. No implicit approval or production writes.

Dependencies must independently attest the exact run/attempt, human approval,
patch scope and writer authorization. A reservation is single-use: any
ambiguous failure stops the transaction without retrying a write.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Target:
    run_id: int
    attempt: int
    sha: str
    branch: str = "automation-sandbox"

def execute(target, *, attest, approve, patch_check, duplicate_check, reserve_once, draft_once):
    if (not isinstance(target, Target) or type(target.run_id) is not int
        or target.run_id <= 0 or type(target.attempt) is not int
        or target.attempt <= 0 or target.branch != "automation-sandbox"
        or not isinstance(target.sha, str) or len(target.sha) != 40
        or any(c not in "0123456789abcdef" for c in target.sha)):
        return "BLOCKED_TARGET"
    # Each dependency is a separately reviewed trusted implementation.
    # Caller-provided strings or booleans are never accepted as authorization.
    for label, check in (
        ("ATTESTATION", attest), ("APPROVAL", approve),
        ("PATCH_SCOPE", patch_check),
    ):
        try:
            if check(target) is not True:
                return "BLOCKED_" + label
        except Exception:
            return "BLOCKED_" + label
    try:
        duplicate = duplicate_check(target)
    except Exception:
        return "BLOCKED_DUPLICATE_LOOKUP"
    if duplicate == "EXISTING_VERIFIED":
        return "EXISTING_DRAFT_REUSED_NO_WRITE"
    if duplicate != "NONE":
        return "BLOCKED_DUPLICATE_STATE"
    try:
        reservation = reserve_once(target)
    except Exception:
        return "BLOCKED_RESERVATION_UNCERTAIN"
    if reservation != "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION":
        return "BLOCKED_RESERVATION"
    # Never retry a writer after reservation. Partial failures require review.
    try:
        created = draft_once(target)
    except Exception:
        return "BLOCKED_DRAFT_UNCERTAIN_MANUAL_REVIEW"
    if created != "SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW":
        return "BLOCKED_DRAFT_UNCERTAIN_MANUAL_REVIEW"
    return "NEW_SANDBOX_DRAFT_CREATED_NO_MERGE_NO_DEPLOY"
