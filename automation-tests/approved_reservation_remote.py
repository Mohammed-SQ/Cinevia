"""Read-only GitHub reservation-state lookup, with fail-closed API handling."""
import urllib.error
from atomic_replay_reservation import reservation_ref
from existing_draft_live import fetch

def inspect(run_id,attempt,token,fetcher=fetch):
    try:
        ref=reservation_ref(run_id,attempt)
    except ValueError:
        return "BLOCKED_INVALID_TARGET"
    if not token:
        return "BLOCKED_MISSING_TOKEN"
    try:
        # A 404 means this particular reservation ref is absent, not that a
        # future create-ref is authorized.
        record=fetcher("/git/ref/"+ref.removeprefix("refs/"),token)
    except urllib.error.HTTPError as exc:
        if exc.code==404:
            return "RESERVATION_REF_ABSENT_READ_ONLY"
        return "BLOCKED_RESERVATION_LOOKUP"
    except Exception:
        return "BLOCKED_RESERVATION_LOOKUP"
    if isinstance(record,dict) and record.get("ref")==ref and record.get("object",{}).get("type")=="commit":
        return "RESERVATION_REF_PRESENT_READ_ONLY"
    return "BLOCKED_AMBIGUOUS_RESERVATION_REF"
