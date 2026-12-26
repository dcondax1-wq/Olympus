"""s-allfive, AFTER THE FACT: every split against today's on REDRAWN histories -> redraw.json (3 processes, 1-2 minutes)
The path test in five.py only covers simulation noise. Here the history itself is redrawn (10-day blocks), then both splits live the same paths."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import five as F  # noqa: E402

HIST, PATHS = 60, 24


def job(j):
    w, lo, hi = j
    sig, cal, st = F.signals(), F.calendar(*F.WORLDS[w]), F.state()
    n, D = len(cal), {}
    for mix in {m for s in F.SPLITS.values() for m in s["mix"].values()}:
        b = F.by_day(sig, mix)
        D[mix] = [b.get(d, ()) for d in cal]
    out = []
    for o in range(lo, hi):
        rng = np.random.default_rng([81, o])
        h = [(s + k) % n for s in rng.integers(0, n, n // 10 + 1) for k in range(10)][:n]
        DD = {m: [q[i] for i in h] for m, q in D.items()}
        row = {s: [] for s in F.SPLITS}
        for p in range(PATHS):
            idx = dict.fromkeys(F.ACC, F.draw(n, np.random.default_rng([82, o, p])))
            for s, split in F.SPLITS.items():
                r = F.life(split, DD, st, idx)
                row[s].append((r[0] - r[1], len(r[2]), F.close_pair(r[2])))
        out.append({s: np.mean(v, axis=0).tolist() for s, v in row.items()})
    return w, out


def main():
    got = {w: [] for w in F.WORLDS}
    with ProcessPoolExecutor(3) as ex:
        for w, out in ex.map(job, [(w, k, k + 10) for w in F.WORLDS for k in range(0, HIST, 10)]):
            got[w] += out
    res = {"histories": HIST, "paths_each": PATHS, "vs_P0": {}}
    for s in F.SPLITS:
        if s == "P0":
            continue
        res["vs_P0"][s] = {}
        for w, rows in got.items():
            d = np.array([[a - b for a, b in zip(r[s], r["P0"])] for r in rows])
            res["vs_P0"][s][w] = {"usd": round(float(d[:, 0].mean())), "usd_p5": round(float(np.percentile(d[:, 0], 5))), "usd_p95": round(float(np.percentile(d[:, 0], 95))),
                                  "share_not_more_usd": round(float((d[:, 0] <= 0).mean()), 3), "lost": round(float(d[:, 1].mean()), 2),
                                  "share_not_fewer_lost": round(float((d[:, 1] >= 0).mean()), 3), "two_in_a_month": round(float(d[:, 2].mean()), 3)}
    json.dump(res, open(os.path.join(HERE, "redraw.json"), "w"), indent=1)
    for s, x in res["vs_P0"].items():
        for w, q in x.items():
            print(s, w, q)


if __name__ == "__main__":
    main()
