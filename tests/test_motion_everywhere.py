"""Every page of his moves (owner 2027-01-01): the fast half of tests/test_motion_everywhere.cjs, so `run_area.py olympus` guards it. The browser half: node tests/test_motion_everywhere.cjs"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    r = subprocess.run(["node", os.path.join(HERE, "test_motion_everywhere.cjs"), "--static"], capture_output=True, text=True, timeout=120)
    print((r.stdout + r.stderr)[-1500:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
