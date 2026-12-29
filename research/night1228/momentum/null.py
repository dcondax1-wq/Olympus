"""The random-entry null, checked: 'same days' leaks (the day was chosen because a breakout happened), '1 to 20 trading days later' is fair (tools/quant/harness.placebo_later, research/wave26/s-book/donor.json). -> null.json"""
from mom import *


@njit(cache=True)
def _null(O, Hi, L, lo, hi_, day, nd, i0, hold, dist, kind, side, pl, spread, e, x, f, pv, comm, y26, n, seed):
    """each draw: same count, stop distance, holding time and share of longs; day moved 1 to `spread` trading days LATER (0 = the same day), random start in [lo, hi_) of that day; side: 0 = random with share pl"""
    np.random.seed(seed); R = np.zeros((n, 2))
    for r in range(n):
        for q in range(len(i0)):
            d = day[i0[q]]
            if spread: d = d + np.random.randint(1, spread + 1); d = d if d < nd else day[i0[q]]
            last = max(hi_[d] - hold[q], lo[d]); a = np.random.randint(lo[d], last + 1); b = min(a + hold[q], hi_[d])
            if b <= a: continue
            s = side if side else (1 if np.random.random() < pl else -1); px = O[b]; k = 2 if kind[q] == 1 else kind[q]
            if dist[q] > 0:
                lv = O[a] - s * dist[q]
                for j in range(a, b):
                    if (s == 1 and L[j] <= lv) or (s == -1 and Hi[j] >= lv):
                        px = (min(lv, O[j]) if s == 1 else max(lv, O[j])) if j > a else lv; k = 1; break
            R[r, y26[q]] += ((px - O[a]) * s - (e + (f if k == 3 else x)) * .25) * pv - comm
    return R


def null(m, t, spread=20, day=False, n=400, fills=MID, comm=COMM, seed=7, nostop=False, side=0):
    i, j = t["i"].to_numpy(np.int64), t["j"].to_numpy(np.int64); lo = np.array([m.at(d, 570) for d in range(m.nd)]) if day else m.d0; dist = t["dist"].to_numpy(float) * (0 if nostop else 1); y = (m.days[m.day[i]].year == 2026).astype(np.int64)
    return _null(m.O, m.Hi, m.L, lo.astype(np.int64), m.out.astype(np.int64), m.day, m.nd, i, np.maximum(j - i, 1), dist, t["kind"].to_numpy(np.int64), side, float((t["side"] == 1).mean()), spread, *map(float, fills), m.pv, comm, np.asarray(y), n, seed)


def pvals(m, t, **k):
    p = usd(m, t); y = (m.days[m.day[t["i"].to_numpy(np.int64)]].year == 2026); a, b = p[~y].sum(), p[y].sum(); R = null(m, t, **k); n = len(R); f = lambda r, v: float(round((1 + (v >= r).sum()) / (n + 1), 3))
    return dict(p_2021_25=f(a, R[:, 0]), p_2026=f(b, R[:, 1]), p_all=f(a + b, R.sum(1)), null_mean=round(float(R.sum(1).mean())))


if __name__ == "__main__":
    m = Mkt("NQ"); Z = (0, 0, 0); F = {}; dayf = lambda t: t[(m.mod[t["i"].to_numpy(np.int64)] >= 570) & (m.mod[t["i"].to_numpy(np.int64)] < 955)].reset_index(drop=True)
    se = lambda R: (round(float(R.sum(1).mean())), round(float(R.sum(1).std() / len(R) ** .5)))
    for r, day in (("T20", False), ("T55", False), ("DT", False), ("MA", False), ("CTA", False), ("VOTE", False), ("D20", False), ("D55", False), ("T20", True), ("T55", True), ("DT", True), ("VOTE", True)):
        t = RULES[r](m); t = dayf(t) if day else t; nm = r + (" day" if day else ""); g = dict(day=day, fills=Z, comm=0.0, n=200)
        F[nm] = dict(gross_same_day_no_stop=se(null(m, t, 0, nostop=True, **g)), gross_same_day=se(null(m, t, 0, **g)), gross_later_days=se(null(m, t, 20, **g)), old=pvals(m, t, spread=0, day=day), fair=pvals(m, t, spread=20, day=day))
        print(nm, len(t), {k: v for k, v in F[nm].items()})
    json.dump(F, open(os.path.join(HERE, "null.json"), "w"), indent=1)
