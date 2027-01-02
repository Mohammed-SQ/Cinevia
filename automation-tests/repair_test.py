"""Isolated fixture test: exercise the actual target module, not a duplicate function."""
import importlib.util
from pathlib import Path

target = Path(__file__).with_name("repair_fixture_target.py")
spec = importlib.util.spec_from_file_location("repair_fixture_target", target)
if spec is None or spec.loader is None:
    raise RuntimeError("Fixture target could not be loaded")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

actual = module.add(2, 3)
assert actual == 5, f"FIXTURE_ROOT_CAUSE: add(2, 3) returned {actual}; expected 5"
print("SELF-HEALING TEST PASSED!")
