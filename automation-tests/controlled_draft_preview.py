"""Read-only controlled Draft PR readiness preview. Never writes to GitHub."""
from evidence_approval_review import evaluate

def preview(run, jobs, log_text, request, run_attempt, expected_attempt):
    result = evaluate(run, jobs, log_text, request, run_attempt, expected_attempt)
    if result != "MANUAL_REVIEW_ONLY_NO_WRITE":
        return "DRAFT_PREVIEW_BLOCKED:" + result
    return "DRAFT_PREVIEW_READY_FOR_HUMAN_REVIEW_NO_WRITE"
