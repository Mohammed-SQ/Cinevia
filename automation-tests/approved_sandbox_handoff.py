"""Manual-environment-gated, read-only proof of sandbox failure and existing Draft.

This does not create a reservation or authorize writing.
"""
from target_run_attestation import fetch_json, assess_sandbox_fixture, assess_v2_fixture
from existing_draft_live import inspect as inspect_draft

def inspect(run_id,attempt,token,fetch=fetch_json,draft_check=inspect_draft,allow_v2=False):
    if type(run_id) is not int or run_id<=0 or type(attempt) is not int or attempt<=0 or not token:
        return "BLOCKED_INVALID_TARGET"
    try:
        run=fetch(f"/actions/runs/{run_id}",token)
        observed=fetch(f"/actions/runs/{run_id}/attempts/{attempt}",token)
        if run.get("run_attempt")!=attempt:
            return "BLOCKED_ATTEMPT_MISMATCH"
        verdict=(assess_v2_fixture(run,observed,run_id) if allow_v2 else assess_sandbox_fixture(run,observed,run_id))
        allowed=("ATTESTED_V2_SANDBOX_FAILURE_REVIEW_ONLY_NO_WRITE" if allow_v2 else "ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE")
        if verdict!=allowed:
            return "BLOCKED_RUN:"+verdict
        draft=draft_check(token)
        if draft!="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE":
            return "BLOCKED_DRAFT:"+draft
        return "APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE"
    except Exception:
        return "BLOCKED_API_ERROR"
