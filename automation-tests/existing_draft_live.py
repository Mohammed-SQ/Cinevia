"""Live read-only verification of the existing bot-created sandbox Draft PR #70."""
import json
import os
import urllib.request
from existing_draft_handoff import assess

ROOT="https://api.github.com/repos/Mohammed-SQ/Cinevia"

def fetch(path,token):
    req=urllib.request.Request(ROOT+path,headers={
        "Accept":"application/vnd.github+json",
        "Authorization":"Bearer "+token,
        "X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=20) as response:
        return json.load(response)

def inspect(token,fetcher=fetch):
    if not token:
        return "BLOCKED_MISSING_TOKEN"
    try:
        pr=fetcher("/pulls/70",token)
        files=fetcher("/pulls/70/files?per_page=100",token)
        branch=fetcher("/branches/automation/self-healing-fixture-draft",token)
        if not isinstance(pr,dict) or not isinstance(files,list) or len(files)!=1:
            return "BLOCKED_INCOMPLETE_REMOTE_DATA"
        f=files[0]
        if (f.get("filename")!="automation-tests/repair_fixture_target.py"
            or f.get("status")!="modified" or f.get("additions")!=1
            or f.get("deletions")!=1 or branch.get("name")!="automation/self-healing-fixture-draft"
            or pr.get("user",{}).get("login")!="github-actions[bot]"):
            return "BLOCKED_UNVERIFIED_REMOTE_CHANGE"
        normalized=dict(state=pr.get("state"),draft=pr.get("draft"),
            merged=pr.get("merged",False),base=pr.get("base",{}).get("ref"),
            head=pr.get("head",{}).get("ref"),
            head_repo_full_name=(pr.get("head",{}).get("repo") or {}).get("full_name"),
            changed_files=pr.get("changed_files"),commits=pr.get("commits"))
        return assess(normalized,f.get("patch"),True)
    except Exception:
        return "BLOCKED_REMOTE_API_ERROR"

if __name__=="__main__":
    result=inspect(os.environ.get("GH_TOKEN",""))
    print("EXISTING_DRAFT_LIVE:",result)
    if result!="EXISTING_SANDBOX_DRAFT_VERIFIED_NO_NEW_WRITE":
        raise SystemExit(1)
