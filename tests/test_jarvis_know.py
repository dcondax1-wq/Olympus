"""JARVIS know (owner 2026-12-25: right answers however he types it): jarvis/know.js finds one fact by meaning; fits() stops a wrong number.

    python -X utf8 -m tests.test_jarvis_know        (node, ~8 s)

Runs tests/test_jarvis_know.mjs (node, no browser) and passes its PASS / FAIL lines through as [PASS] / [FAIL] (tests/run_area.py counts them).
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    p = subprocess.run(["node", os.path.join(ROOT, "tests", "test_jarvis_know.mjs")], cwd=ROOT, capture_output=True, text=True,
                       errors="replace", timeout=300)
    out = (p.stdout or "") + (p.stderr or "")
    ok = bad = 0
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith(("PASS ", "[PASS]", "ok ")):
            ok += 1
            print("[PASS] " + s.split(" ", 1)[1] if " " in s else "[PASS] " + s)
        elif s.startswith(("FAIL ", "[FAIL]", "not ok ")):
            bad += 1
            print("[FAIL] " + s.split(" ", 1)[1] if " " in s else "[FAIL] " + s)
    if p.returncode != 0 and not bad:
        bad += 1
        print("[FAIL] node tests/test_jarvis_know.mjs exited " + str(p.returncode) + ": " + out.strip().splitlines()[-1][:300] if out.strip() else "")
    print(f"\n{ok}/{ok + bad} passed")
    return 0 if p.returncode == 0 and not bad and ok else 1


if __name__ == "__main__":
    sys.exit(main())
