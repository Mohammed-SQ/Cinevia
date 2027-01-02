"""Read-only V2 reservation readiness check; never reserves or authorizes a writer."""
import re
from atomic_replay_reservation import reservation_ref
from sandbox_atomic_live_probe import existing_ref

RUN_ID = 53219882817
ATTEMPT = 1
SHA = "2df47ba6f785f6debec5f88b574b4bf6581115f9"

def inspect(token, evidence, lookup=existing_ref):
    if evidence != "V2_ATTESTED_REVIEW_ONLY_WRITER_NOT_AUTHORIZED":
        return "BLOCKED_V2_EVIDENCE"
    if not isinstance(token, str) or not token:
        return "BLOCKED_TOKEN"
    ref = reservation_ref(RUN_ID, ATTEMPT)
    try:
        state = lookup(ref, SHA, token)
    except Exception:
        return "BLOCKED_RESERVATION_LOOKUP"
    if state == "ABSENT":
        return "V2_MARKER_ABSENT_REVIEW_ONLY_NO_WRITE"
    if state == "EXISTS_MATCHING":
        return "V2_MARKER_EXISTS_REVIEW_ONLY_NO_WRITE"
    return "BLOCKED_RESERVATION_STATE"
