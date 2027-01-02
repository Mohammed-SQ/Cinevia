"""Five integration gates in one CI run, with negative cases and no network writes."""
import sys
import unittest
from dataclasses import replace
sys.path.insert(0, "automation-tests")
from final_e2e_batch_gate import Inputs, evaluate

GOOD = Inputs(True, True, True, True, True)

class FiveGateBatch(unittest.TestCase):
    def test_01_failure_detection(self):
        self.assertEqual(evaluate(replace(GOOD, failure_attested=False)), "BLOCKED_FAILURE")
    def test_02_independent_approval(self):
        self.assertEqual(evaluate(replace(GOOD, independent_approval=False)), "BLOCKED_APPROVAL")
    def test_03_sandbox_patch_scope(self):
        self.assertEqual(evaluate(replace(GOOD, exact_sandbox_patch=False)), "BLOCKED_SCOPE")
        self.assertEqual(evaluate(replace(GOOD, production_write_requested=True)), "BLOCKED_SCOPE")
    def test_04_atomic_reservation_and_replay(self):
        self.assertEqual(evaluate(replace(GOOD, atomic_reservation_verified=False)), "BLOCKED_RESERVATION")
        self.assertEqual(evaluate(replace(GOOD, duplicate_found=True)), "REUSE_DRAFT_NO_WRITE")
    def test_05_draft_writer_boundary(self):
        self.assertEqual(evaluate(replace(GOOD, draft_scope_verified=False)), "BLOCKED_DRAFT_SCOPE")
        self.assertEqual(evaluate(GOOD), "PREFLIGHT_PASSED_SEPARATE_WRITE_REVIEW_REQUIRED")

if __name__ == "__main__":
    unittest.main(verbosity=2)
