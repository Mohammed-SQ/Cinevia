"""Narrow GitHub Draft writer for the already authorized second sandbox fixture.

Only callable after independent approval, run attestation and atomic reservation.
No merge, deploy, branch mutation, or arbitrary file changes.
"""
import json
import urllib.error
import urllib.request

API="https://api.github.com/repos/Mohammed-SQ/Cinevia"
HEAD="automation/self-healing-e2e-fixture-20261231"
BASE="automation-sandbox"
PATH="automation-tests/self_healing_e2e_fixture_case2.py"

def api_call(token,method,path,payload=None):
    request=urllib.request.Request(API+path,method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                 "Content-Type":"application/json","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(request,timeout=20) as response:
        return json.load(response)

def write_or_reuse(token,approval,attestation,reservation,client=api_call):
    if approval!="HUMAN_APPROVED_SANDBOX_E2E":
        return "BLOCKED_APPROVAL"
    if attestation!="ATTESTED_NEW_SANDBOX_FAILURE":
        return "BLOCKED_ATTESTATION"
    if reservation!="RESERVATION_CREATED_NO_WRITE_AUTHORIZATION":
        return "BLOCKED_RESERVATION"
    if not token:return "BLOCKED_TOKEN"
    try:
        head=client(token,"GET","/branches/"+HEAD)
        base=client(token,"GET","/branches/"+BASE)
        if head.get("name")!=HEAD or base.get("name")!=BASE:
            return "BLOCKED_BRANCHES"
        # Check exact changed files using the compare endpoint.
        diff=client(token,"GET","/compare/"+BASE+"..."+HEAD)
        files=diff.get("files")
        if not isinstance(files,list) or len(files)!=1 or files[0].get("filename")!=PATH or files[0].get("status")!="added":
            return "BLOCKED_PATCH_SCOPE"
        prs=client(token,"GET","/pulls?state=open&per_page=100")
        if not isinstance(prs,list) or len(prs)>=100:
            return "BLOCKED_PAGINATION"
        matching=[p for p in prs if p.get("head",{}).get("ref")==HEAD]
        if matching:
            return ("EXISTING_SANDBOX_DRAFT_REUSED_NO_WRITE" if len(matching)==1
                and matching[0].get("draft") is True and matching[0].get("base",{}).get("ref")==BASE
                else "BLOCKED_AMBIGUOUS_DUPLICATE")
        # Only a Draft, targeting the sandbox, never an automatic merge.
        created=client(token,"POST","/pulls",{
            "title":"[Sandbox only] Automated second E2E Draft fixture",
            "head":HEAD,"base":BASE,"draft":True,
            "body":"Sandbox fixture only. Human review required; no merge or deployment."})
        if (created.get("draft") is True and created.get("base",{}).get("ref")==BASE
            and created.get("head",{}).get("ref")==HEAD):
            return "SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW"
        return "BLOCKED_UNVERIFIED_CREATE"
    except urllib.error.HTTPError as exc:
        # A concurrent 422 must not be treated as a successful create.
        return "BLOCKED_API_"+str(exc.code)
    except Exception:
        return "BLOCKED_API_ERROR"
