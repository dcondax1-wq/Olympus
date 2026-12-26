"""s-nightly amendment 3: 60-trade average against the number of real winners (over 0.3R) in the last 60. Writes winners.json."""
import json, os, sys
from multiprocessing import Pool
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import numpy as np  # noqa: E402
import nightly_strategy as N  # noqa: E402

LV = {"GREEN": 0, "AMBER": 1, "RED": 2}
four = lambda r, win: (*([float((np.asarray(r[-60:]) > 0.3).sum()) if i == 1 and win else x for i, x in enumerate(N.stats(r))]),)


def draw(rng, days, need):
    r, n = [], len(days)
    while len(r) < need:
        i = int(rng.integers(0, n)); r += [x for j in range(5) for x in days[(i + j) % n]]
    return r


def job(a):
    bot, win, good, mkt, days = a
    rng = np.random.default_rng(31)
    s = [np.sort(c) for c in np.array([four(draw(rng, good, 60), win) for _ in range(10000)]).T]
    lo = lambda i, x: 100 * np.searchsorted(s[i], x, "right") / 10000
    hi = lambda i, x: 100 * (10000 - np.searchsorted(s[i], x, "left")) / 10000
    rng, first, red, nights, n = np.random.default_rng(32), [], 0, 0, len(days)
    for _ in range(400):
        r, k, f, lv = draw(rng, good, 60), 0, None, 0
        while k < 252:
            i = int(rng.integers(0, n))
            for j in range(5):
                if days[(i + j) % n]:
                    r += days[(i + j) % n]; a_, b_, c_, d_ = four(r, win)
                    lv = max(LV[N.level(p, N.FORM_RED)] for p in (lo(0, a_), lo(1, b_), 2 * min(hi(2, c_), hi(3, d_ - 1e-9))))
                k += 1; nights += 1; red += lv == 2
                if lv == 2 and f is None:
                    f = k
        first.append(f or 9999)
    return f"{bot}|{mkt}|{'winners' if win else 'average'}", {"red_nights": round(100 * red / nights, 2), "red_by_1_month": round(100 * np.mean(np.array(first) <= 21), 1),
                                                              "red_by_3_months": round(100 * np.mean(np.array(first) <= 63), 1), "median_sessions": float(np.median(first))}


if __name__ == "__main__":
    T = N.rerun(); J = []
    for b in N.NAMES:
        g, o = N.by_day(T[b], T["sess"], *N.TESTED), N.by_day(T[b], T["sess"], *N.OLD)
        J += [(b, w, g, m, d) for w in (False, True) for m, d in (("good", g), ("2021-25", o))]
    with Pool(3) as p:
        out = dict(p.map(job, J, chunksize=1))
    q = lambda b, m, w: out[f"{b}|{m}|{w}"]
    out["swap"] = all(q(b, "2021-25", "winners")["red_by_3_months"] > q(b, "2021-25", "average")["red_by_3_months"] and q(b, "good", "winners")["red_nights"] < 2 for b in N.NAMES)
    json.dump(out, open(os.path.join(HERE, "winners.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, v)
