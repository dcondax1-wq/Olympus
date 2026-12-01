"""Run the factory on this lane's specs, writing cards + batch report into this lane folder (not the shared checkout)."""
import os
import sys

REPO = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
LANE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools", "factory"))
sys.path.insert(0, REPO)
os.chdir(REPO)
import run as R  # noqa: E402

R.OUT_DIR = os.path.join(LANE, "cards")
sys.exit(R.main(sys.argv[1:]))
