"""Read-only remote state check for known sandbox Draft PR target.

No write authorization. An absent branch and absent PR do not prove atomicity.
"""
import urllib.error
import urllib.parse
from fixture_attempt_log_reader import fetch_json
from live_pr_dedup import REPO,BASE,HEAD

def classify(branch, pulls):
    if not isinstance(branch, dict) or branch.get("exists") is not False:
        return "BLOCKED_BRANCH_PRESENT_OR_UNKNOWN"
    if not isinstance(pulls,list) or len(pulls)>=100:
        return "BLOCKED_PR_LIST_INCOMPLETE"
    for pr in pulls:
        if not isinstance(pr,dict):
            return "BLOCKED_PR_METADATA"
        head,base=pr.get("head"),pr.get("base")
        if not isinstance(head,dict) or not isinstance(base,dict):
            return "BLOCKED_PR_METADATA"
        hrepo=head.get("repo")
        if not isinstance(hrepo,dict) or not all(isinstance(v,str) and v for v in
            (head.get("ref"),base.get("ref"),hrepo.get("full_name"))):
            return "BLOCKED_PR_METADATA"
        if head["ref"]==HEAD and hrepo["full_name"]==REPO and base["ref"]==BASE:
            return "BLOCKED_EXISTING_PROPOSAL"
    return "REMOTE_STATE_REVIEW_ONLY_NO_WRITE"

def inspect_remote(token):
    branch_path="/branches/"+urllib.parse.quote(HEAD,safe="")
    try:
        fetch_json(branch_path,token)
    except urllib.error.HTTPError as exc:
        if exc.code!=404:
            return "BLOCKED_BRANCH_QUERY"
        branch={"exists":False}
    except Exception:
        return "BLOCKED_BRANCH_QUERY"
    else:
        branch={"exists":True}
    # All states, not only open PRs. A full page is ambiguous and blocks.
    query=urllib.parse.urlencode({"state":"all","base":BASE,"per_page":100})
    try:
        pulls=fetch_json("/pulls?"+query,token)
    except Exception:
        return "BLOCKED_PR_QUERY"
    return classify(branch,pulls)
