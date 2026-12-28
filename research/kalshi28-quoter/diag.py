"""After the main run (added 2026-12-28 about 11:01 ET, not in PREREG.md, never picked from): is the loss made by the strict fill rule or by our speed? python diag.py DATADIR"""
import sys, glob, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import sim

def job(a):
    f, room, cells = a; sim.ROOM = room; r = sim.one(f, cells); return room, r

if __name__ == "__main__":
    fs = sorted(glob.glob(sys.argv[1] + "/*.npz")); cells = [(e, l, "half") for e in (.01, .02, .04) for l in (0, 1, 3)] + [(e, 0, "own") for e in (.01, .02, .04)]
    jobs = [(f, room, cells) for room in (.001, .01) for f in fs]
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(job, jobs, chunksize=6))
    rng = np.random.default_rng(1)
    for room in (.001, .01):
        print(f"\na fill needs a trade {100*room:.1f}c past us\n  e   L(s) fair |" + "".join(f"   {c}: c/contract (90%)      " for c in ("BTC", "ETH", "SOL", "XRP")))
        for c in cells:
            k = f"{c[0]}|{c[1]}|{c[2]}"; line = f"  {c[0]:.2f} {c[1]}  {c[2]:4} |"
            for coin in ("BTC", "ETH", "SOL", "XRP"):
                rows = [r for q, r in R if q == room and r["coin"] == coin]
                if not rows: line += " -"; continue
                b = sim.boot(rows, k, rng, 1500); line += f"  {b[1]:6.2f} ({b[2][0]:.1f} to {b[2][1]:.1f}) n{round(np.mean([r['cells'][k]['k'] for r in rows]))}"
            print(line)
