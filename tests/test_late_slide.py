"""A page that comes late is no error (2027-01-01): runs tests/test_late_slide.cjs (a browser, about 15 s), so `run_area.py olympus` guards it."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    r = subprocess.run(["node", os.path.join(HERE, "test_late_slide.cjs")], capture_output=True, text=True, encoding="utf-8", timeout=180)
    print((r.stdout + r.stderr)[-3000:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
