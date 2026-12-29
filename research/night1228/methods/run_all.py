"""Rerun the whole lane, one command: python -X utf8 research/night1228/methods/run_all.py   (4 CPUs, needs numba; steps on one line run side by side)"""
import os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); t0 = time.time(); ENV = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMBA_NUM_THREADS="1")
STEPS = [["gatesim"], ["family"], ["standard", "known", "why", "mill_audit"], ["ten"], ["attack", "check", "exits", "mill_exits"], ["luck", "paper_gate", "paper", "fair_real"], ["past", "hqlead"], ["fair"], ["build"]]
if "--no-sims" in sys.argv: STEPS = STEPS[2:]                          # keep the made-up strategies already on disk
for L in STEPS:
    t = time.time(); P = [(s, subprocess.Popen([sys.executable, "-X", "utf8", s + ".py"], cwd=H, env=ENV, stdout=open(os.path.join(H, s + ".log"), "w"), stderr=subprocess.STDOUT)) for s in L]
    bad = [s for s, p in P if p.wait()]; print(f"{' '.join(L):40s} {'FAILED, see the .log of ' + ' '.join(bad) if bad else 'ok'} {time.time() - t:4.0f} s", flush=True)
    if bad: sys.exit(1)
print(f"done in {time.time() - t0:.0f} s")
