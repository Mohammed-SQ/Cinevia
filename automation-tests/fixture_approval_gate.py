"""Pure sandbox fixture approval gate; never performs GitHub writes."""
from dataclasses import dataclass

EXPECTED_REPO = "Mohammed-SQ/Cinevia"
EXPECTED_BRANCH = "automation-sandbox"
EXPECTED_PATH = "automation-tests/repair_fixture_target.py"
EXPECTED_BROKEN = "def add(a, b):\n    return a - b\n"
EXPECTED_FIXED = "def add(a, b):\n    return a + b\n"
CONFIRMATION = "CREATE_SANDBOX_DRAFT"

@dataclass(frozen=True)
class Request:
    repo: str
    branch: str
    actor: str
    event: str
    confirmation: str
    target_path: str
    before: str
    after: str
    already_proposed: bool = False

def decision(request):
    if (request.repo != EXPECTED_REPO or request.branch != EXPECTED_BRANCH
            or request.actor != "Mohammed-SQ" or request.event != "workflow_dispatch"
            or request.target_path != EXPECTED_PATH):
        return "BLOCKED_CONTEXT"
    if request.before != EXPECTED_BROKEN or request.after != EXPECTED_FIXED:
        return "BLOCKED_UNVERIFIED_FIXTURE"
    if request.already_proposed:
        return "BLOCKED_DUPLICATE"
    if request.confirmation != CONFIRMATION:
        return "BLOCKED_APPROVAL_REQUIRED"
    return "SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW"
