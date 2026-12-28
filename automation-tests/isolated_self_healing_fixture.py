"""Isolated self-healing fixture. No repository, network, or production writes."""
import argparse
import tempfile
import unittest
from pathlib import Path

FIXTURE_BROKEN = "def add(a, b):\n    return a - b\n"
FIXTURE_FIXED = "def add(a, b):\n    return a + b\n"


def verify(path):
    namespace = {}
    exec(compile(path.read_text(), str(path), "exec"), namespace)
    return namespace["add"](2, 3) == 5


def repair(path):
    before = path.read_text()
    if before != FIXTURE_BROKEN:
        return False
    path.write_text(FIXTURE_FIXED)
    return True


class SelfHealingFixture(unittest.TestCase):
    def test_broken_then_repaired(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.py"
            path.write_text(FIXTURE_BROKEN)
            self.assertFalse(verify(path), "Failure must be reproduced")
            self.assertTrue(repair(path), "Known fixture should be repaired")
            self.assertTrue(verify(path), "Repaired fixture must pass")
            self.assertEqual(path.read_text(), FIXTURE_FIXED)

    def test_unknown_failure_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.py"
            original = "def add(a, b):\n    return 999\n"
            path.write_text(original)
            self.assertFalse(repair(path))
            self.assertEqual(path.read_text(), original)

    def test_repair_is_not_reapplied(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.py"
            path.write_text(FIXTURE_FIXED)
            self.assertFalse(repair(path))
            self.assertTrue(verify(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
