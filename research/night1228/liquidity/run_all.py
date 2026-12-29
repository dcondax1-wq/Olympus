"""THE ONE COMMAND: python -X utf8 research/night1228/liquidity/run_all.py   (under 4 minutes on 4 cores; reads data/ only, no orders)
tests -> every stage -> results.json and the trade lists. Stops at the first thing that fails."""
import os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); t0 = time.time()
for wave in (["test_engine.py", "test_dayread.py", "grid.py", "lit_ruler.py"], ["bare.py", "dayread.py", "checks.py"], ["attack.py"], ["later.py"], ["extra.py e", "extra.py c", "extra.py x", "why.py"], ["book.py"], ["results.py"]):
    P = [(w, subprocess.Popen([sys.executable, "-X", "utf8"] + w.split(), cwd=H, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for w in wave]
    for w, p in P:
        o = p.communicate()[0]; print(f"\n===== {w}  ({time.time() - t0:.0f} s)\n{o}", flush=True)
        if p.returncode: [q.kill() for _, q in P]; sys.exit(f"FAILED: {w}")
print(f"\nall done in {time.time() - t0:.0f} s")
