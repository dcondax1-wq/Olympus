"""Test 3: ATLAS's own code on markets with no readable direction (every 5m bar's move flipped by a fair coin, volatility untouched).

    python3 -X utf8 nopattern.py 200 4      # markets, processes -> $ATL_TMP/nopattern.jsonl (resumes); summary by report.py
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np
import lib as L

PATH = os.path.join(os.environ["ATL_TMP"], "nopattern.jsonl")
PERS = {**L.PER, "2026 Jul-Dec": ("2026-07-01", L.END), "all": (L.SINCE, L.END)}


def score(T):
    S = {**{m: T[m] for m in L.MEM}, "BOOK": L.book(T)}
    return {k: {p: {c: {q: x.get(q) for q in ("n", "net", "avg_r", "pf", "win")} for c, x in ((c, L.st(U, *z, c)) for c in ("C1", "CM"))}
                for p, z in PERS.items()} for k, U in S.items()}


def job(seed):
    df, tries = L.flip(L.tape(), np.random.default_rng([26, seed]))
    return {"seed": seed, "tries": tries, "s": score(L.Gen(df).all())}


if __name__ == "__main__":
    n, p = int(sys.argv[1]), int(sys.argv[2])
    have = [json.loads(x) for x in open(PATH)] if os.path.exists(PATH) else []
    done = {r["seed"] for r in have}
    with open(PATH, "a") as fh:
        if -1 not in done:
            r = {"seed": -1, "s": score(L.Gen(L.tape()).all())}     # the real tape on the same 5m path, no LIT rule
            fh.write(json.dumps(r) + "\n"); fh.flush()
        t0 = time.time()
        with Pool(p, maxtasksperchild=8) as po:
            for i, r in enumerate(po.imap_unordered(job, [s for s in range(n) if s not in done])):
                fh.write(json.dumps(r) + "\n"); fh.flush()
                if i % 20 == 0:
                    print(i, f"{time.time() - t0:.0f}s", flush=True)
