"""End-to-end sandbox decision rehearsal. No network writes.

Only an independently reviewed future workflow may call a write primitive.
"""
from live_reservation_opt_in import run as review
from atomic_replay_reservation import reservation_ref

def decide(env, attest, remote_check, existing_refs):
    result=review(env,attest=attest,remote_check=remote_check)
    if result!="RESERVATION_REVIEW_ONLY_NO_WRITE":
        return "BLOCKED_REVIEW:"+result
    try:
        ref=reservation_ref(int(env["TARGET_RUN_ID"]),int(env["TARGET_ATTEMPT"]))
    except (KeyError,ValueError,TypeError):
        return "BLOCKED_INVALID_RESERVATION"
    if existing_refs is None or not isinstance(existing_refs,set):
        return "BLOCKED_UNKNOWN_REMOTE_STATE"
    if ref in existing_refs:
        return "BLOCKED_REPLAY"
    return "DRAFT_PROPOSAL_PREVIEW_ONLY_NO_WRITE"

def main():
    print("No reservation, branch, PR, repair, merge or deployment authorized.")

if __name__=="__main__":
    main()
