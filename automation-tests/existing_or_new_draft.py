"""Classify an already-created sandbox Draft as the completed proposal.

This is a read-only handoff, not an authorization to create another PR.
"""
from existing_draft_handoff import assess

def decide(existing_pr, patch, branch_exists, duplicate_status):
    if duplicate_status=="BLOCKED_DUPLICATE":
        result=assess(existing_pr,patch,branch_exists)
        if result=="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE":
            return "EXISTING_DRAFT_REUSE_NO_WRITE"
        return "BLOCKED_DUPLICATE_UNVERIFIED:"+result
    if duplicate_status=="NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY":
        return "NO_EXISTING_DRAFT_REQUIRES_SEPARATE_APPROVAL"
    return "BLOCKED_UNKNOWN_DUPLICATE_STATE"
