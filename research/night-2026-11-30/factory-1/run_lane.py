"""Run the factory on this lane's specs, writing cards under this lane dir (never into the shared checkout)."""
import glob, os, sys
REPO = '/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night'
LANE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, 'tools', 'factory'))
sys.path.insert(0, REPO)
os.chdir(REPO)
import run as RUN  # noqa: E402
RUN.OUT_DIR = os.path.join(LANE, 'cards')
sys.exit(RUN.main(sorted(glob.glob(os.path.join(LANE, 'specs', 'f1_*.py'))) + ['--batch', 'night-f1'] + sys.argv[1:]))
