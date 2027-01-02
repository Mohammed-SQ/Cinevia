"""Deterministic repair proposal for a single sandbox fixture; no network or repo writes."""
import argparse
import difflib
from pathlib import Path

PATH = "automation-tests/repair_fixture_target.py"
BROKEN = "def add(a, b):\n    return a - b\n"
FIXED = "def add(a, b):\n    return a + b\n"


def proposal(path, approved=False):
    original = Path(path).read_text()
    if original != BROKEN:
        return None
    if not approved:
        return None
    return FIXED


def diff():
    return "".join(difflib.unified_diff(
        BROKEN.splitlines(True), FIXED.splitlines(True),
        fromfile="a/" + PATH, tofile="b/" + PATH))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if not args.preview:
        raise SystemExit("BLOCKED: only --preview is permitted")
    print("SANDBOX FIXTURE ONLY; NOT A PRODUCTION REPAIR")
    print(diff())
    print("DRAFT PR ELIGIBILITY: MANUAL APPROVAL REQUIRED")
    print("No files changed; no GitHub write, merge, or deployment")


if __name__ == "__main__":
    main()
