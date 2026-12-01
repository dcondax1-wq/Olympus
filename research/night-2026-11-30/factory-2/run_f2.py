"""Runs the unchanged factory (tools/factory/run.py main) with OUT_DIR pointed at this lane folder (nothing written to the checkout)."""
import os, sys
R = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
sys.path.insert(0, os.path.join(R, "tools", "factory")); sys.path.insert(0, R)
import run  # noqa: E402
run.OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards")
sys.exit(run.main(sys.argv[1:]))
