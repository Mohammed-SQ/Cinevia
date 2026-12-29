import pathlib
import unittest

workflow = pathlib.Path('.github/workflows/sandbox-draft-manual-trigger.yml').read_text()
class WiringTests(unittest.TestCase):
    def test_shared_policy_before_writer(self):
        self.assertLess(workflow.index('Enforce shared fixture approval gate before writes'),
                        workflow.index('Validate fixture and create sandbox-only Draft PR'))
    def test_shared_policy_loaded_readonly(self):
        self.assertIn('ref: automation-controller',workflow)
        self.assertIn('persist-credentials: false',workflow)
        self.assertIn('from fixture_approval_gate import Request',workflow)
    def test_duplicate_and_refusal(self):
        self.assertIn("'--state', 'all'",workflow)
        self.assertIn('SHARED_APPROVAL_GATE:',workflow)
        self.assertIn("if result != 'SANDBOX_DRAFT_ELIGIBLE_FOR_MANUAL_REVIEW':",workflow)
    def test_no_deploy_or_merge(self):
        self.assertNotIn('gh pr merge',workflow)
        self.assertNotIn('wrangler pages deploy',workflow)
if __name__ == '__main__':
    unittest.main(verbosity=2)
