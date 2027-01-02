"""Fail-closed V2 evidence/writer boundary contracts."""
import base64
import sys
import unittest
sys.path.insert(0, "automation-tests")
from v2_write_boundary import review
from v2_failure_preflight import EXPECTED

RUN = {
    "id": 53219882817, "run_attempt": 1,
    "repository": {"full_name": "Mohammed-SQ/Cinevia"},
    "path": ".github/workflows/self-healing-e2e-fixture-v2.yml",
    "name": "CINEVIA Isolated E2E Fixture V2",
    "head_branch": "automation-sandbox", "event": "workflow_dispatch",
    "status": "completed", "conclusion": "failure",
    "head_sha": "2df47ba6f785f6debec5f88b574b4bf6581115f9",
}

def client_for(run, step="Verify real sandbox arithmetic assertion"):
    def fetch(path):
        if path.endswith("/jobs?per_page=100"):
            return {"total_count": 1, "jobs": [{
                "name": "isolated-failure", "conclusion": "failure",
                "steps": [{"name": step, "conclusion": "failure"}],
            }]}
        if path.startswith("/actions/runs/"):
            return run
        if path.startswith("/contents/"):
            return {"content": base64.b64encode(EXPECTED.encode()).decode()}
        raise AssertionError(path)
    return fetch

class BoundaryTests(unittest.TestCase):
    def test_verified_v2_never_grants_writer(self):
        self.assertEqual(review("mock", client_for(RUN)),
                         "V2_ATTESTED_REVIEW_ONLY_WRITER_NOT_AUTHORIZED")

    def test_wrong_source_sha_blocks(self):
        self.assertTrue(review("mock", client_for(dict(RUN, head_sha="0"*40)))
                        .startswith("BLOCKED_V2_EVIDENCE:"))

    def test_wrong_failure_step_blocks(self):
        self.assertTrue(review("mock", client_for(RUN, "Unexpected failure"))
                        .startswith("BLOCKED_V2_EVIDENCE:"))

    def test_missing_token_blocks(self):
        self.assertEqual(review("", client_for(RUN)),
                         "BLOCKED_V2_EVIDENCE:BLOCKED_TOKEN")

if __name__ == "__main__":
    unittest.main(verbosity=2)
