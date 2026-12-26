"""s-allfive, AFTER THE FACT: is "30% of the room instead of 40%" real? -> attack.json (3 processes, about a minute)
1. neighbours 20-50%  2. entries 4 ticks worse  3. the HISTORY redrawn (the path test only covers simulation noise)  4. which account it comes from"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import five as F  # noqa: E402

_C = {}


def setup(w, slip):
    if (w, slip) not in _C:
        sig = [(d, a, z, m, u - 0.5 * slip, r) for d, a, z, m, u, r in F.signals()]
        cal = F.calendar(*F.WORLDS[w])
        _C[(w, slip)] = {x: (lambda b: [b.get(d, ()) for d in cal])(F.by_day(sig, x)) for x in set(F.P0.values())}, len(cal), F.state()
    return _C[(w, slip)]


def job(j):
    kind, w, room, slip, paths, outer = j
    D, n, st = setup(w, slip)
    out = []
    if kind == "redraw":                                    # a new history made of 10-day blocks, then the same paths for 30% and 40%
        for o in range(*outer):
            rng = np.random.default_rng([77, o])
            h = [(s + k) % n for s in rng.integers(0, n, n // 10 + 1) for k in range(10)][:n]
            DD = {m: [q[i] for i in h] for m, q in D.items()}
            d = []
            for p in range(paths):
                idx = dict.fromkeys(F.ACC, F.draw(n, np.random.default_rng([78, o, p])))
                a, b = (F.life({"mix": F.P0, "room": r}, DD, st, idx) for r in (0.3, 0.4))
                d.append(a[0] - a[1] - b[0] + b[1])
            out.append(float(np.mean(d)))
        return j, out
    mix = F.P0
    for p in range(paths):
        idx = dict.fromkeys(F.ACC, F.draw(n, np.random.default_rng([91, p])))
        out.append(F.life({"mix": mix, "room": room}, D, st, idx))
    return j, out


def main():
    jobs = [("room", w, r, s, 400, None) for w in F.WORLDS for r, s in ((0.2, 0), (0.25, 0), (0.3, 0), (0.35, 0), (0.4, 0), (0.5, 0), (0.3, 4), (0.4, 4))]
    jobs += [("redraw", w, 0.3, 0, 30, (k, k + 20)) for w in F.WORLDS for k in range(0, 80, 20)]
    res = {"room": {}, "redraw": {}}
    red = {w: [] for w in F.WORLDS}
    with ProcessPoolExecutor(3) as ex:
        for (kind, w, r, s, _, _), out in ex.map(job, jobs):
            if kind == "redraw":
                red[w] += out
            else:
                res["room"].setdefault(f"{int(r * 100)}% room" + (f", entries {s} ticks worse" if s else ""), {})[w] = F.summary(out)
    for w, v in red.items():
        v = np.array(v)
        res["redraw"][w] = {"mean": round(float(v.mean())), "p5": round(float(np.percentile(v, 5))), "p95": round(float(np.percentile(v, 95))), "share_30_not_better": round(float((v <= 0).mean()), 3), "histories": len(v)}
    json.dump(res, open(os.path.join(HERE, "attack.json"), "w"), indent=1)
    for k, x in res["room"].items():
        print(k, {w: (q["score"], q["score_p50"], q["lost_mean"], q["two_in_a_month"], q["any_payout"]) for w, q in x.items()})
    print(res["redraw"])


if __name__ == "__main__":
    main()
