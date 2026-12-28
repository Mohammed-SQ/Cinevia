"""Fail-closed, read-only handoff decision. No writes or repair authorization."""
import argparse
from ci_failure_draft_gate import inspect

HISTORICAL_RUN = 49921217848
FIXTURE_PATH = "automation-tests/repair_fixture_target.py"

def decide(run_id, run, jobs, root_cause_verified=False, explicit_approval=False):
    if run_id != HISTORICAL_RUN or inspect(run, jobs) != "SANDBOX_REVIEW_REQUIRED":
        return "BLOCKED_UNKNOWN_FAILURE"
    if not root_cause_verified:
        return "BLOCKED_ROOT_CAUSE_UNVERIFIED"
    if not explicit_approval:
        return "BLOCKED_APPROVAL_REQUIRED"
    # This gate never authorizes repair; only a later scoped, reviewed workflow can.
    return "MANUAL_REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True, type=int)
    args = parser.parse_args()
    print("PROPOSAL_HANDOFF: BLOCKED_ROOT_CAUSE_UNVERIFIED" if args.run_id == HISTORICAL_RUN else "PROPOSAL_HANDOFF: BLOCKED_UNKNOWN_FAILURE")
    print("Read-only preview. No repair, branch, issue, or PR created.")

if __name__ == "__main__":
    main()
