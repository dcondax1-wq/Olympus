"""One command for the whole study: python -X utf8 research/quant/study1221/run_all.py  (about 1 minute). Paper research only."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for step in (["audit.py"], ["signals.py"], ["strategies.py"], ["selection.py"], ["selection.py", "--ic"], ["f7_overnight.py"]):
    print("==", " ".join(step), flush=True)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, step[0])] + step[1:], cwd=HERE, check=True)
