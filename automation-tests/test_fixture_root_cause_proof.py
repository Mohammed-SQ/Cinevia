import sys
import unittest
sys.path.insert(0, "automation-tests")
from fixture_root_cause_proof import prove
from fixture_approval_gate import EXPECTED_PATH, EXPECTED_BROKEN, EXPECTED_FIXED
from ci_failure_draft_gate import ALLOWED_WORKFLOW, ALLOWED_WORKFLOW_PATH

def run():
    return {"repository":{"full_name":"Mohammed-SQ/Cinevia"},
            "head_branch":"automation-sandbox","status":"completed",
            "conclusion":"failure","name":ALLOWED_WORKFLOW,
            "path":ALLOWED_WORKFLOW_PATH,"event":"push"}
def jobs():
    return [{"name":"repair-test","conclusion":"failure","status":"completed",
             "steps":[{"name":"Run self-healing test","conclusion":"failure"}]}]
def check(**changes):
    data=dict(run=run(),jobs=jobs(),path=EXPECTED_PATH,source=EXPECTED_BROKEN,
              observed=-1,expected=5,proposed=EXPECTED_FIXED)
    data.update(changes)
    return prove(**data)

class ProofTests(unittest.TestCase):
    def test_exact_fixture_evidence(self):
        self.assertEqual(check(),"KNOWN_FIXTURE_PROOF_FOR_REVIEW_ONLY")
    def test_unrelated_ci_failure(self):
        bad=run();bad["head_branch"]="samsung-remote-fix"
        self.assertEqual(check(run=bad),"BLOCKED_CI_METADATA")
    def test_changed_source(self):
        self.assertEqual(check(source="def add(a,b): return a+b"),"BLOCKED_SOURCE_MISMATCH")
    def test_changed_target(self):
        self.assertEqual(check(path="webapp/index.html"),"BLOCKED_SOURCE_MISMATCH")
    def test_unverified_output(self):
        self.assertEqual(check(observed=5),"BLOCKED_UNVERIFIED_RESULT")
        self.assertEqual(check(observed="not checked"),"BLOCKED_UNVERIFIED_RESULT")
    def test_unknown_patch(self):
        self.assertEqual(check(proposed="rm -rf /"),"BLOCKED_SOURCE_MISMATCH")

if __name__=="__main__":
    unittest.main(verbosity=2)
