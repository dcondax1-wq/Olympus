"""JARVIS ACT (tools/web_public/jarvis/act.js): python -X utf8 -m tests.test_jarvis_act (~5 s, node, no network). The checks are in the .mjs."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not shutil.which("node"):
    print("SKIP: node is not on this machine")
    sys.exit(0)
sys.exit(subprocess.run(["node", os.path.join(ROOT, "tests", "test_jarvis_act.mjs")], timeout=170).returncode)
