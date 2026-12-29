"""Fail-closed read-only check for existing sandbox fixture proposals."""
import urllib.parse
from fixture_attempt_log_reader import fetch_json

REPO = "Mohammed-SQ/Cinevia"
BASE = "automation-sandbox"
HEAD = "automation/self-healing-fixture-draft"

def classify_pulls(pulls, total_count):
    if not isinstance(pulls, list) or type(total_count) is not int or total_count != len(pulls) or total_count > 100:
        return "BLOCKED_INCOMPLETE_PR_LIST"
    for pr in pulls:
        if not isinstance(pr, dict):
            return "BLOCKED_INVALID_PR_METADATA"
        head = pr.get("head")
        base = pr.get("base")
        if not isinstance(head, dict) or not isinstance(base, dict):
            return "BLOCKED_INVALID_PR_METADATA"
        head_repo = head.get("repo")
        if (not isinstance(head.get("ref"), str) or not head["ref"] or
                not isinstance(base.get("ref"), str) or not base["ref"] or
                not isinstance(head_repo, dict) or
                not isinstance(head_repo.get("full_name"), str) or
                not head_repo["full_name"]):
            return "BLOCKED_INVALID_PR_METADATA"
        if (head.get("ref") == HEAD and
                head_repo["full_name"] == REPO and
                base.get("ref") == BASE):
            return "BLOCKED_DUPLICATE"
    return "NO_OPEN_DUPLICATE_FOUND_REVIEW_ONLY"

def check_open_proposals(token):
    # GitHub API list only; closed PRs and remote races need separate controls.
    params = urllib.parse.urlencode({"state":"open","base":BASE,"per_page":100})
    pulls = fetch_json("/pulls?" + params, token)
    if not isinstance(pulls, list) or len(pulls) >= 100:
        return "BLOCKED_INCOMPLETE_PR_LIST"
    return classify_pulls(pulls, len(pulls))
