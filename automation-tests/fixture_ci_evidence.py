"""Strict read-only parser for known fixture assertion evidence.

Log text is untrusted; matching evidence never grants repair authorization.
"""
import re
from fixture_root_cause_proof import prove

MARKER = re.compile(r"^AssertionError: FIXTURE_ROOT_CAUSE: add\(2, 3\) returned (-?[0-9]+); expected ([0-9]+)$")
# GitHub's raw job logs prefix each line with an ISO-8601 UTC timestamp.
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z ")
NUMBERED = re.compile(r"^\s*\d+\s+")

def parse_evidence(log_text):
    if not isinstance(log_text, str) or len(log_text) > 200000:
        return None
    matches = []
    for line in log_text.splitlines():
        line = STAMP.sub("", line, count=1)
        line = NUMBERED.sub("", line, count=1)
        m = MARKER.fullmatch(line)
        if m:
            matches.append((int(m.group(1)), int(m.group(2))))
    return matches[0] if len(matches) == 1 else None

def classify(run, jobs, path, source, proposed, log_text):
    evidence = parse_evidence(log_text)
    if evidence is None:
        return "BLOCKED_MISSING_OR_AMBIGUOUS_EVIDENCE"
    observed, expected = evidence
    return prove(run, jobs, path, source, observed, expected, proposed)
