"""The owner's hearts (12-25) + JARVIS's brief: the node and browser suites as one area entry.   python -X utf8 -m tests.test_hearts"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUITES = ("test_jarvis_figure.mjs", "test_jarvis_brief.mjs", "test_hearts.cjs")


def main() -> int:
    bad = 0
    env = dict(os.environ)
    if "NODE_PATH" not in env:
        r = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True)
        env["NODE_PATH"] = r.stdout.strip()
    ps = [(s, subprocess.Popen(["node", os.path.join("tests", s)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")) for s in SUITES]
    for s, p in ps:
        try:
            out = p.communicate(timeout=240)[0]
        except subprocess.TimeoutExpired:
            p.kill()
            out = (p.communicate()[0] or "") + "\ntimeout"
            p.returncode = 1
        bad += p.returncode != 0
        print(f"[{'PASS' if p.returncode == 0 else 'FAIL'}] {s}" + ("" if p.returncode == 0 else "\n" + out[-2500:]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
