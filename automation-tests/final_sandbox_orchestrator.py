"""One fail-closed orchestrator for existing sandbox Draft reuse.
No new Draft creation, merge, deployment, or production reservation.
"""
import os,sys
sys.path.insert(0,"automation-tests")
from approved_sandbox_handoff import inspect as approved
from sandbox_atomic_live_probe import probe_ref, existing_ref
from target_run_attestation import fetch_json
from existing_draft_live import inspect as draft

RUN=49921217848
ATTEMPT=1
def execute(token, handoff=approved, get_run=fetch_json,
            check_ref=existing_ref, check_draft=draft):
    if not token:
        return "BLOCKED_MISSING_TOKEN"
    # Each prerequisite must pass in sequence; no partial success accepted.
    if handoff(RUN,ATTEMPT,token)!="APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_HANDOFF"
    try:
        run=get_run(f"/actions/runs/{RUN}",token)
        sha=run.get("head_sha") if isinstance(run,dict) else None
        if not isinstance(sha,str) or len(sha)!=40:
            return "BLOCKED_TARGET_SHA"
        marker=check_ref(probe_ref(RUN,ATTEMPT),sha,token)
    except Exception:
        return "BLOCKED_REMOTE_STATE"
    if marker!="EXISTS_MATCHING":
        return "BLOCKED_ATOMIC_MARKER_"+str(marker)
    if check_draft(token)!="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE":
        return "BLOCKED_EXISTING_DRAFT"
    return "EXISTING_SANDBOX_DRAFT_REUSED_AFTER_VERIFIED_APPROVAL_AND_ATOMIC_MARKER_NO_WRITE"

if __name__=="__main__":
    verdict=execute(os.getenv("GH_TOKEN",""))
    print(verdict)
    if verdict!="EXISTING_SANDBOX_DRAFT_REUSED_AFTER_VERIFIED_APPROVAL_AND_ATOMIC_MARKER_NO_WRITE":
        sys.exit(1)
