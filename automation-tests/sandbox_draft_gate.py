"""Strict sandbox-only gate for a proposed repair Draft PR."""
import os
import unittest

def allowed(event, ref, actor, approved, target, source_verified):
    return (event == "workflow_dispatch"
            and ref == "refs/heads/automation-sandbox"
            and actor == "Mohammed-SQ"
            and approved == "CREATE_SANDBOX_DRAFT"
            and target == "automation-tests/repair_fixture_target.py"
            and source_verified is True)

class GateTests(unittest.TestCase):
    def test_approved_sandbox(self):
        self.assertTrue(allowed("workflow_dispatch","refs/heads/automation-sandbox","Mohammed-SQ","CREATE_SANDBOX_DRAFT","automation-tests/repair_fixture_target.py",True))
    def test_reject_every_other_context(self):
        good = ["workflow_dispatch","refs/heads/automation-sandbox","Mohammed-SQ","CREATE_SANDBOX_DRAFT","automation-tests/repair_fixture_target.py",True]
        for index,bad in enumerate(["pull_request","refs/heads/samsung-remote-fix","someone-else","", "webapp/src/app.ts",False]):
            candidate=good.copy()
            candidate[index]=bad
            with self.subTest(index=index):
                self.assertFalse(allowed(*candidate))

if __name__ == "__main__":
    unittest.main(verbosity=2)
