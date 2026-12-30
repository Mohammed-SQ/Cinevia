"""Bind explicit dispatch input to GitHub runner-provided identity; no writes."""
import os
import re
from trusted_dispatch_approval import Dispatch,verify

def from_environment(env):
    run=env.get("TARGET_RUN_ID","")
    attempt=env.get("TARGET_ATTEMPT","")
    if not re.fullmatch(r"[1-9][0-9]{0,19}",run) or not re.fullmatch(r"[1-9][0-9]{0,5}",attempt):
        return "BLOCKED_INVALID_TARGET"
    d=Dispatch(
        repository=env.get("RUNNER_REPOSITORY",""),
        actor=env.get("RUNNER_ACTOR",""),
        triggering_actor=env.get("RUNNER_TRIGGERING_ACTOR",""),
        event_name=env.get("RUNNER_EVENT",""),
        ref=env.get("RUNNER_REF",""),
        workflow_ref=env.get("RUNNER_WORKFLOW_REF",""),
        target_run_id=int(run),target_attempt=int(attempt),
        approved_run_id=int(run),approved_attempt=int(attempt),
        confirmation=env.get("APPROVAL_CONFIRMATION",""))
    return verify(d)

if __name__=="__main__":
    result=from_environment(os.environ)
    print("RUNNER_BOUND_APPROVAL:",result)
    print("Review-only; no repair or Draft PR authorized.")
    if result!="TRUSTED_DISPATCH_CONTEXT_REVIEW_ONLY_NO_WRITE":
        raise SystemExit(1)
