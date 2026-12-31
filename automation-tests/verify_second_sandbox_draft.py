"""Live read-only validation of the separately authorized second sandbox Draft PR."""
import os
import sys
sys.path.insert(0,"automation-tests")
from existing_draft_live import fetch
PR=112
HEAD="automation/self-healing-e2e-fixture-20261231"
PATH="automation-tests/self_healing_e2e_fixture_case2.py"
def verify(token, api=fetch):
    if not token:
        return "BLOCKED_MISSING_TOKEN"
    try:
        pr=api("/pulls/112",token)
        files=api("/pulls/112/files?per_page=100",token)
        if not isinstance(pr,dict) or not isinstance(files,list):
            return "BLOCKED_API_SHAPE"
        if (pr.get("number")!=PR or pr.get("state")!="open" or pr.get("draft") is not True
            or pr.get("base",{}).get("ref")!="automation-sandbox"
            or pr.get("head",{}).get("ref")!=HEAD
            or (pr.get("head",{}).get("repo") or {}).get("full_name")!="Mohammed-SQ/Cinevia"
            or pr.get("changed_files")!=1 or pr.get("commits")!=1):
            return "BLOCKED_PR_SCOPE"
        if len(files)!=1 or files[0].get("filename")!=PATH or files[0].get("status")!="added":
            return "BLOCKED_FILE_SCOPE"
        return "SECOND_SANDBOX_DRAFT_VERIFIED_NO_MERGE_NO_WRITE"
    except Exception:
        return "BLOCKED_API_ERROR"
if __name__=="__main__":
    result=verify(os.environ.get("GH_TOKEN",""))
    print("SECOND_DRAFT:",result)
    sys.exit(0 if result=="SECOND_SANDBOX_DRAFT_VERIFIED_NO_MERGE_NO_WRITE" else 1)
