"""Consolidated read-only verification of three already executed sandbox milestones.
Does not prove automatic repair orchestration or perform any write.
"""
import os,sys
sys.path.insert(0,"automation-tests")
from approved_sandbox_handoff import inspect as handoff
from sandbox_atomic_live_probe import probe_ref,existing_ref,request
from existing_draft_live import inspect as draft
from v2_failure_preflight import verify_live_v2

RUN=49921217848
ATTEMPT=1
def main(token):
    if not token:
        raise RuntimeError("BLOCKED_MISSING_TOKEN")
    # V2: Verify the exact isolated arithmetic failure separately from legacy controller evidence.
    v2_handoff=handoff(53219882817,1,token,allow_v2=True)
    print("V2_FAILURE_HANDOFF:",v2_handoff)
    if v2_handoff!="APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE":
        raise RuntimeError("BLOCKED_V2_HANDOFF")
    v2=verify_live_v2(token)
    print("V2_NEW_FAILURE:",v2)
    if v2!="V2_FAILED_ASSERTION_STEP_ATTESTED_READ_ONLY_NO_WRITE":
        raise RuntimeError("BLOCKED_V2_EVIDENCE")
    # Keep the earlier historical run/draft/atomic evidence independent.
    result=handoff(RUN,ATTEMPT,token)
    print("LEGACY_FAILURE_AND_DRAFT:",result)
    if result!="APPROVED_SANDBOX_HANDOFF_REVIEW_ONLY_NO_WRITE":
        raise RuntimeError("BLOCKED_LEGACY_HANDOFF")
    result=draft(token)
    print("EXISTING_DRAFT:",result)
    if result!="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE":
        raise RuntimeError("BLOCKED_DRAFT")
    from target_run_attestation import fetch_json
    run=fetch_json(f"/actions/runs/{RUN}",token)
    sha=run.get("head_sha")
    result=existing_ref(probe_ref(RUN,ATTEMPT),sha,token)
    print("ATOMIC_MARKER:",result)
    if result!="EXISTS_MATCHING":
        raise RuntimeError("BLOCKED_MARKER")
    print("NOT_A_FRESH_END_TO_END_AUTOMATIC_REPAIR_EXECUTION")
if __name__=="__main__":
    main(os.environ.get("GH_TOKEN",""))
