"""Fail-closed read-only composition; never creates a Git ref or PR."""
import re
from target_run_attestation import inspect
from reservation_readonly_identity import verify
from reservation_bridge import evaluate as preview

def evaluate(env, attest=inspect, plan=preview):
    if verify(env)!="RESERVATION_IDENTITY_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_IDENTITY"
    token=env.get("GH_TOKEN","")
    if not isinstance(token,str) or not token:
        return "BLOCKED_TOKEN"
    try:
        run=int(env["TARGET_RUN_ID"])
        attempt=int(env["TARGET_ATTEMPT"])
        evidence=attest(run,attempt,token)
    except Exception:
        return "BLOCKED_ATTESTATION_ERROR"
    if evidence!="ATTESTED_FAILURE_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_ATTESTATION:"+str(evidence)
    # Existing preview uses the original dispatch policy and is expected
    # to fail closed for this dedicated workflow until explicitly reviewed.
    try:
        readiness=plan(env)
    except Exception:
        return "BLOCKED_READINESS_ERROR"
    if not isinstance(readiness,str) or not readiness.startswith("RESERVATION_PLAN_REVIEW_ONLY_NO_WRITE:"):
        return "BLOCKED_READINESS:"+str(readiness)
    return "ATTESTED_RESERVATION_REVIEW_ONLY_NO_WRITE"
