"""JARVIS's AI brain (jarvis/agent.js + chain.js, owner 2026-12-25): python -X utf8 -m tests.test_jarvis_agent (~40 s, no network, no real key).
The checks are in tests/test_jarvis_agent.mjs (keys as one brain, limits, the four streams, pictures, the number check, privacy, "yes", stop) and
tests/test_jarvis_agent_live.cjs (the JARVIS tab in a real browser with a fake Groq; it skips itself when node has no Playwright)."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not shutil.which("node"):
    print("SKIP: node is not on this machine")
    sys.exit(0)
codes = [subprocess.run(["node", os.path.join(ROOT, "tests", f)], timeout=120).returncode for f in ("test_jarvis_agent.mjs", "test_jarvis_agent_live.cjs")]
sys.exit(1 if any(codes) else 0)
