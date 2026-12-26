"""The agency wave's node suites (tests/test_w26_a*.mjs), each in its own process, three at a time.

    python -X utf8 -m tests.test_w26_a_node
Runs: test_w26_a-ads.mjs, test_w26_a-email.mjs, test_w26_a-film.mjs, test_w26_a-portal.mjs, test_w26_a-reviews.mjs, test_w26_a_ops.mjs,
test_w26_a_seo.mjs, test_w26_v-agency.mjs, and any new test_w26_a*.mjs / v-*.mjs that lands beside them.
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(path: str) -> tuple:
    try:
        p = subprocess.run(["node", path], cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=240)
    except subprocess.TimeoutExpired:
        return path, False, "timeout"
    out = (p.stdout or "") + (p.stderr or "")
    why = next((ln.strip() for ln in out.splitlines() if "FAIL" in ln or ln.startswith("not ok") or "Error" in ln), out[-200:])
    return path, p.returncode == 0, why[:220]


def main() -> int:
    files = sorted(f for pat in ("test_w26_a*.mjs", "test_w26_v-*.mjs") for f in glob.glob(os.path.join(ROOT, "tests", pat)))
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for path, ok, why in ex.map(run, files):
            print(f"[{'PASS' if ok else 'FAIL'}] {os.path.basename(path)}{'' if ok else '  ' + why}", flush=True)
            bad += not ok
    print(f"[{'PASS' if files else 'FAIL'}] found {len(files)} node suites")
    return 1 if bad or not files else 0


if __name__ == "__main__":
    sys.exit(main())
