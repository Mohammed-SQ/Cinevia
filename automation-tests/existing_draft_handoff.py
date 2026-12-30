"""Inspect the already-created sandbox Draft PR; never create another."""
from fixture_approval_gate import EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED
REPO="Mohammed-SQ/Cinevia"
BASE="automation-sandbox"
HEAD="automation/self-healing-fixture-draft"
EXPECTED_DIFF="@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a - b\n+    return a + b"

def assess(pr, diff, branch_exists):
    if not isinstance(pr,dict) or branch_exists is not True:
        return "BLOCKED_MISSING_DRAFT"
    if (pr.get("state")!="open" or pr.get("draft") is not True
        or pr.get("merged") is not False or pr.get("base")!=BASE
        or pr.get("head")!=HEAD or pr.get("head_repo_full_name")!=REPO
        or pr.get("changed_files")!=1 or pr.get("commits")!=1):
        return "BLOCKED_DRAFT_SCOPE"
    if not isinstance(diff,str) or diff.strip()!=EXPECTED_DIFF:
        return "BLOCKED_UNVERIFIED_FIXTURE_DIFF"
    return "EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE"
