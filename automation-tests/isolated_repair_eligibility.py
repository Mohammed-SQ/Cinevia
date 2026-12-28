"""Fail-closed eligibility gate for an isolated, allowlisted CI repair fixture.

This does not authorize repairs of production GitHub Actions runs.
"""
import unittest

ALLOWED_WORKFLOW = "CINEVIA Isolated CI Recovery Integration"
ALLOWED_JOB = "simulated-ci-recovery"
ALLOWED_STEP = "Reproduce known failure in temporary workspace"
ALLOWED_REF = "test/self-healing-local-fixture"


def eligible(record):
    if not isinstance(record, dict):
        return False
    required = {
        "repository": "Mohammed-SQ/Cinevia",
        "workflow": ALLOWED_WORKFLOW,
        "job": ALLOWED_JOB,
        "failed_step": ALLOWED_STEP,
        "ref": ALLOWED_REF,
        "status": "completed",
        "conclusion": "failure",
        "attempt": 1,
        "fixture_signature": "add(2,3): subtraction instead of addition",
    }
    if any(record.get(k) != v for k, v in required.items()):
        return False
    return (
        isinstance(record.get("run_id"), int)
        and record["run_id"] > 0
        and isinstance(record.get("head_sha"), str)
        and len(record["head_sha"]) == 40
        and all(c in "0123456789abcdef" for c in record["head_sha"])
        and record.get("source_verified") is True
        and record.get("user_approved") is True
        and record.get("production") is False
    )


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.good = {
            "repository": "Mohammed-SQ/Cinevia",
            "workflow": ALLOWED_WORKFLOW,
            "job": ALLOWED_JOB,
            "failed_step": ALLOWED_STEP,
            "ref": ALLOWED_REF,
            "status": "completed",
            "conclusion": "failure",
            "attempt": 1,
            "fixture_signature": "add(2,3): subtraction instead of addition",
            "run_id": 12345,
            "head_sha": "a" * 40,
            "source_verified": True,
            "user_approved": True,
            "production": False,
        }

    def test_positive_fixture(self):
        self.assertTrue(eligible(self.good))

    def test_missing_or_wrong_metadata_denied(self):
        for field, value in (
            ("source_verified", False),
            ("user_approved", False),
            ("production", True),
            ("ref", "samsung-remote-fix"),
            ("workflow", "CINEVIA Web player"),
            ("failed_step", "Deploy to Cloudflare Pages"),
            ("head_sha", "bad"),
            ("status", "in_progress"),
            ("conclusion", "success"),
            ("attempt", 2),
            ("fixture_signature", "unknown"),
        ):
            with self.subTest(field=field):
                candidate = dict(self.good)
                candidate[field] = value
                self.assertFalse(eligible(candidate))

    def test_no_unverified_or_missing_records(self):
        self.assertFalse(eligible({}))
        self.assertFalse(eligible(None))
        candidate = dict(self.good)
        del candidate["source_verified"]
        self.assertFalse(eligible(candidate))


if __name__ == "__main__":
    unittest.main(verbosity=2)
