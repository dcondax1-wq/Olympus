"""The 30 questions the owner is most likely to ask JARVIS (team wave 12-25): python -X utf8 -m tests.test_jarvis_30 (~2 s, node, no network).
The checks are in tests/test_jarvis_30.mjs: the exact numbers, their source, and "Ask Claude for the next click." instead of any arming, phrase,
sizing or order advice, whichever engine wrote the answer."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not shutil.which("node"):
    print("SKIP: node is not on this machine")
    sys.exit(0)
sys.exit(subprocess.run(["node", os.path.join(ROOT, "tests", "test_jarvis_30.mjs")], timeout=120).returncode)
