"""Run the complete non-graphical Bombardment3DGame automated suite."""

from pathlib import Path
import subprocess
import sys


GAME_DIR = Path(__file__).resolve().parent.parent
TESTS = (
    GAME_DIR / "tests" / "test_logic.py",
    GAME_DIR / "tests" / "test_offscreen_smoke.py",
)

for test_path in TESTS:
    print("Running {}".format(test_path.name), flush=True)
    completed = subprocess.run(
        [sys.executable, "-B", str(test_path)],
        cwd=GAME_DIR,
        check=False,
    )
    if completed.returncode != 0:
        sys.exit(completed.returncode)

print("PASS - complete automated suite")
