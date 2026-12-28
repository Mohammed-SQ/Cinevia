"""Static safety regression for sandbox Draft PR approval step."""
import pathlib
import unittest

path = pathlib.Path(".github/workflows/sandbox-draft-manual-trigger.yml")
workflow = path.read_text()
class WorkflowTests(unittest.TestCase):
    def test_approval_step_precedes_writer(self):
        self.assertLess(workflow.index("Verify explicit approval and exact fixture"),workflow.index("Validate fixture and create sandbox-only Draft PR"))
    def test_fail_closed_checks(self):
        for check in ("GITHUB_REPOSITORY", "GITHUB_ACTOR", "GITHUB_EVENT_NAME", "GITHUB_REF", "APPROVAL", "p.is_file() and p.read_text() == expected", "if not all(checks)"):
            with self.subTest(check=check):
                self.assertIn(check,workflow)
    def test_no_automatic_trigger_or_deploy(self):
        self.assertIn("workflow_dispatch:",workflow)
        self.assertNotIn("schedule:",workflow)
        self.assertNotIn("gh pr merge",workflow)
        self.assertNotIn("wrangler pages deploy",workflow)
if __name__=="__main__":
    unittest.main(verbosity=2)
