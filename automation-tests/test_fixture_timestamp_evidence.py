import sys
import unittest
sys.path.insert(0,"automation-tests")
from fixture_ci_evidence import parse_evidence

LINE="AssertionError: FIXTURE_ROOT_CAUSE: add(2, 3) returned -1; expected 5"
STAMP="2026-12-29T22:15:30.1234567Z "

class TimestampEvidenceTests(unittest.TestCase):
    def test_raw_timestamped_assertion(self):
        self.assertEqual(parse_evidence(STAMP+LINE),(-1,5))
    def test_numbered_assertion(self):
        self.assertEqual(parse_evidence("8 "+LINE),(-1,5))
    def test_source_line_not_evidence(self):
        self.assertIsNone(parse_evidence(STAMP+'assert actual == 5, f"FIXTURE_ROOT_CAUSE: add(2, 3) returned {actual}; expected 5"'))
    def test_duplicate_executed_assertions_rejected(self):
        self.assertIsNone(parse_evidence(STAMP+LINE+"\n"+STAMP+LINE))
    def test_conflicting_assertions_rejected(self):
        self.assertIsNone(parse_evidence(STAMP+LINE+"\n"+STAMP+LINE.replace("-1","0")))
    def test_unknown_prefix_rejected(self):
        self.assertIsNone(parse_evidence("untrusted "+STAMP+LINE))
    def test_unexpected_timestamp_format_rejected(self):
        self.assertIsNone(parse_evidence("2026/12/29 22:15:30 "+LINE))
if __name__=="__main__":
    unittest.main(verbosity=2)
