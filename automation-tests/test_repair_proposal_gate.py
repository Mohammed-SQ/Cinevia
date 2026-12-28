import runpy
import tempfile
import unittest
from pathlib import Path

m = runpy.run_path("automation-tests/repair_proposal_gate.py", run_name="gate")
class GateTests(unittest.TestCase):
    def test_exact_fixture_requires_approval(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture.py"
            p.write_text(m["BROKEN"])
            self.assertIsNone(m["proposal"](p))
            self.assertEqual(m["proposal"](p, approved=True), m["FIXED"])
            self.assertEqual(p.read_text(), m["BROKEN"])
    def test_unknown_content_denied(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture.py"
            p.write_text("def add(a,b): return 42\n")
            self.assertIsNone(m["proposal"](p, approved=True))
    def test_fixed_fixture_denied(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture.py"
            p.write_text(m["FIXED"])
            self.assertIsNone(m["proposal"](p, approved=True))
if __name__ == "__main__":
    unittest.main(verbosity=2)
