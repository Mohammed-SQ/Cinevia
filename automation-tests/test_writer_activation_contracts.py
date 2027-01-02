"""Consolidated static security contracts for the approved sandbox writer."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/sandbox-e2e-live-draft.yml").read_text()
WRITER = (ROOT / "automation-tests/sandbox_fresh_e2e_writer.py").read_text()

class WriterActivationContracts(unittest.TestCase):
    def test_01_read_only_default_permissions(self):
        self.assertIn("permissions:\n  contents: read\n  actions: read\n  pull-requests: read\n", WORKFLOW)
        self.assertIn("approved-sandbox-draft:\n    permissions:\n      contents: write", WORKFLOW)
    def test_02_environment_approval_and_dispatch(self):
        self.assertIn("workflow_dispatch:", WORKFLOW)
        self.assertIn("environment: sandbox-approval", WORKFLOW)
        self.assertIn("github.actor == 'Mohammed-SQ'", WORKFLOW)
    def test_03_no_credential_persistence_and_no_auto_merge(self):
        self.assertIn("persist-credentials: false", WORKFLOW)
        self.assertNotIn("/merge", WRITER)
        self.assertNotIn("deploy", WORKFLOW.lower())
    def test_04_atomic_reservation_before_draft(self):
        self.assertLess(WRITER.index('marker = f"refs/heads/automation-approval-used/'),
                        WRITER.index('pr = client("POST", "/pulls"'))
        self.assertIn("BLOCKED_BASE_CHANGED_PREWRITE", WRITER)
    def test_05_sandbox_scope_and_patch_verification(self):
        self.assertIn('BASE = "automation-sandbox"', WRITER)
        self.assertIn('files[0].get("filename") != FIXTURE', WRITER)
        self.assertIn('"draft": True', WRITER)
if __name__ == "__main__":
    unittest.main(verbosity=2)
