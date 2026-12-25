"""The 30 questions the owner is most likely to ask JARVIS (team wave 12-25): python -X utf8 -m tests.test_jarvis_30 (~30 s, node, no network).
The checks are in tests/test_jarvis_30.mjs: the exact numbers, their source, and "Ask Claude for the next click." instead of any arming, phrase,
sizing or order advice, whichever engine wrote the answer. Then tests/test_jarvis_core_live.cjs: the core, the answer card, the Night report and
Glance in a real browser (it skips itself when node has no Playwright)."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not shutil.which("node"):
    print("SKIP: node is not on this machine")
    sys.exit(0)
codes = [subprocess.run(["node", os.path.join(ROOT, "tests", f)], timeout=170).returncode for f in ("test_jarvis_30.mjs", "test_jarvis_core_live.cjs")]
sys.exit(1 if any(codes) else 0)
