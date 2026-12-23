"""Build the member trade cache (NQ + ES) for every rule passing screen S, in parallel."""
import os, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import universe as UV, members as MB

def job(a):
    lane, mid, sym = a
    t0 = time.time()
    try:
        t = MB.member(lane, mid, sym)
        return lane, mid, sym, (None if t is None else len(t)), round(time.time() - t0)
    except Exception as e:
        return lane, mid, sym, f"ERR {type(e).__name__}: {e}", round(time.time() - t0)

if __name__ == "__main__":
    U, _ = UV.universe()
    S = UV.screen(U)
    jobs = [(u["lane"], u["id"], s) for u in S for s in ("NQ", "ES")]
    with Pool(3) as p:
        for r in p.imap_unordered(job, jobs):
            print(*r, flush=True)
