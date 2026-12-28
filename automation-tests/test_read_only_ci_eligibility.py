"""Mocked tests of the read-only CI metadata adapter."""
import runpy
import unittest

m = runpy.run_path("automation-tests/read_only_ci_eligibility.py", run_name="adapter")
inspect = m["inspect"]


class Tests(unittest.TestCase):
    def setUp(self):
        self.run = {"repository": {"full_name": "Mohammed-SQ/Cinevia"},
                    "name": "CINEVIA Isolated CI Recovery Integration",
                    "head_branch": "test/self-healing-local-fixture",
                    "status": "completed", "conclusion": "failure"}
        self.jobs = {"total_count": 1, "jobs": [{"name": "simulated-ci-recovery",
                    "conclusion": "failure", "steps": [
                        {"name": "Reproduce known failure in temporary workspace", "conclusion": "failure"}]}]}

    def test_matching_metadata_still_requires_review(self):
        self.assertTrue(inspect(self.run, self.jobs).startswith("MANUAL_REVIEW"))

    def test_nonfailed_run_blocked(self):
        self.run["conclusion"] = "success"
        self.assertTrue(inspect(self.run, self.jobs).startswith("BLOCKED"))

    def test_production_branch_blocked(self):
        self.run["head_branch"] = "samsung-remote-fix"
        self.assertTrue(inspect(self.run, self.jobs).startswith("BLOCKED"))

    def test_unknown_failure_blocked(self):
        self.jobs["jobs"][0]["steps"][0]["name"] = "Deploy to Cloudflare Pages"
        self.assertTrue(inspect(self.run, self.jobs).startswith("BLOCKED"))

    def test_ambiguous_jobs_blocked(self):
        self.jobs["total_count"] = 2
        self.assertTrue(inspect(self.run, self.jobs).startswith("BLOCKED"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
