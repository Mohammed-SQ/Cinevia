"""V2 failed-run evidence to safe draft-writer boundary; review-only, no writes.

A historical V2 failure is NOT proof of a fresh approved repair. The policy
intentionally refuses to promote read-only attestation into write authority.
"""
from v2_failure_preflight import verify_live_v2
from new_failure_e2e_gate import Evidence, decide

def review(token, client=None):
    verdict = verify_live_v2(token, client)
    if verdict != "V2_FAILED_ASSERTION_STEP_ATTESTED_READ_ONLY_NO_WRITE":
        return "BLOCKED_V2_EVIDENCE:" + verdict
    # Evidence-only check: no independently approved patch or fresh atomic
    # reservation has been established for this V2 run.
    boundary = decide(Evidence(
        failed_run_verified=True,
        human_approved=False,
        exact_patch_verified=False,
        atomic_reservation_created=False,
        duplicate_draft_found=False,
        sandbox_only=True,
    ))
    if boundary != "BLOCKED_NO_APPROVAL":
        return "BLOCKED_UNEXPECTED_POLICY"
    return "V2_ATTESTED_REVIEW_ONLY_WRITER_NOT_AUTHORIZED"
