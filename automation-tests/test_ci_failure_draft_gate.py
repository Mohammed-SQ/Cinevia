import importlib.util
import unittest

spec = importlib.util.spec_from_file_location("gate", "automation-tests/ci_failure_draft_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

def run(**kw):
    data = dict(repository={"full_name":gate.REPO}, head_branch="automation-sandbox",
                status="completed", conclusion="failure", name=gate.ALLOWED_WORKFLOW,
                path=gate.ALLOWED_WORKFLOW_PATH, event="push")
    data.update(kw)
    return data

def jobs(**kw):
    data = dict(name="repair-test", status="completed", conclusion="failure",
                steps=[{"name":"Run self-healing test","conclusion":"failure"}])
    data.update(kw)
    return [data]

class Tests(unittest.TestCase):
    def test_historical_failure_metadata(self):
        # Run 49921217848 / attempt 1, from actual GitHub Actions metadata.
        self.assertEqual(gate.inspect(run(), jobs()), "SANDBOX_REVIEW_REQUIRED")

    def test_reject_untrusted_runs(self):
        for key, value in [
            ("head_branch","samsung-remote-fix"), ("conclusion","success"),
            ("status","in_progress"), ("event","pull_request"),
            ("name","CINEVIA Web player"), ("path",".github/workflows/other.yml"),
            ("repository",{"full_name":"other/repo"})
        ]:
            with self.subTest(key=key):
                self.assertEqual(gate.inspect(run(**{key:value}), jobs()), "MANUAL_REVIEW")

    def test_reject_unknown_or_incomplete_jobs(self):
        for candidate in [
            [], jobs(name="Build"), jobs(status="in_progress"),
            jobs(conclusion="success"), jobs(steps=[]),
            jobs(steps=[{"name":"Different step","conclusion":"failure"}]),
            jobs() + jobs()
        ]:
            with self.subTest(candidate=candidate):
                self.assertEqual(gate.inspect(run(), candidate), "MANUAL_REVIEW")

if __name__ == "__main__":
    unittest.main(verbosity=2)
