"""Locate and run the complete automated suite from the project directory."""

from pathlib import Path
import subprocess
import sys


PROJECT_DIR = Path(__file__).resolve().parent
LOCAL_TESTS = PROJECT_DIR / "tests" / "run_tests.py"
WORKSPACE_TESTS = PROJECT_DIR.parent / "tests" / "run_tests.py"
runner = LOCAL_TESTS if LOCAL_TESTS.is_file() else WORKSPACE_TESTS

if not runner.is_file():
    sys.exit("Unable to find tests/run_tests.py")

completed = subprocess.run(
    [sys.executable, "-B", str(runner)],
    cwd=runner.parent.parent,
    check=False,
)
sys.exit(completed.returncode)
