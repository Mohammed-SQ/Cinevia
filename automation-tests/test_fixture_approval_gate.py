import sys
import unittest
from dataclasses import replace
sys.path.insert(0, "automation-tests")
from fixture_approval_gate import Request, decision, EXPECTED_BROKEN, EXPECTED_FIXED, EXPECTED_PATH, CONFIRMATION

def good():
    return Request("Mohammed-SQ/Cinevia","automation-sandbox","Mohammed-SQ",
                   "workflow_dispatch",CONFIRMATION,EXPECTED_PATH,EXPECTED_BROKEN,EXPECTED_FIXED)

class ApprovalTests(unittest.TestCase):
    def test_known_fixture_with_confirmation(self):
        self.assertEqual(decision(good()),"SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW")
    def test_missing_or_wrong_confirmation(self):
        for token in ("", "YES", "CREATE_SANDBOX_DRAFT "):
            self.assertEqual(decision(replace(good(),confirmation=token)),"BLOCKED_APPROVAL_REQUIRED")
    def test_unknown_fixture_refused(self):
        for changed in (replace(good(),before="unknown"),replace(good(),after="unknown")):
            self.assertEqual(decision(changed),"BLOCKED_UNVERIFIED_FIXTURE")
    def test_wrong_context_refused(self):
        for changed in (replace(good(),repo="other/repo"),
                        replace(good(),branch="samsung-remote-fix"),
                        replace(good(),actor="another-user"),
                        replace(good(),event="push"),
                        replace(good(),target_path="webapp/index.html")):
            self.assertEqual(decision(changed),"BLOCKED_CONTEXT")
    def test_duplicate_refused(self):
        self.assertEqual(decision(replace(good(),already_proposed=True)),"BLOCKED_DUPLICATE")

if __name__ == "__main__":
    unittest.main(verbosity=2)
