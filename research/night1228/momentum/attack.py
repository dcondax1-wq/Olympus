"""Every registered attack on the 13 rules -> attacks.json and the printed summary. One command reruns the lane: see run.py"""
from engine import *
JUDGED = [r for r in RULES if r != "LONG"]; CLOCKED = ["T20", "T55", "DT", "MA", "CTA", "VOTE"]
m = Mkt("NQ")
yr = lambda t: m.days[m.day[t["i"].to_numpy(np.int64)]].year.to_numpy()
def split(t, fills=MID): p = usd(m, t, fills); y = yr(t); return round(p[y < 2026].sum()), round(p[y == 2026].sum())
MO21, MO26 = (m.days.year < 2026).sum() / 21, (m.days.year == 2026).sum() / 21


@njit(cache=True)
def _twins(O, Hi, L, d0, out, day, i0, hold, dist, kind, pl, e, x, f, pv, comm, y26, n, seed):
    np.random.seed(seed); R = np.zeros((n, 2))
    for r in range(n):
        for q in range(len(i0)):
            d = day[i0[q]]; hi = out[d] - hold[q]; a = d0[d] + (np.random.randint(0, hi - d0[d] + 1) if hi > d0[d] else 0); b = min(a + hold[q], out[d])
            s = 1 if np.random.random() < pl else -1; px = O[b]; k = kind[q]; k = 2 if k == 1 else k
            if dist[q] > 0:
                lv = O[a] - s * dist[q]
                for j in range(a, b):
                    if (s == 1 and L[j] <= lv) or (s == -1 and Hi[j] >= lv):
                        px = (min(lv, O[j]) if s == 1 else max(lv, O[j])) if j > a else lv; k = 1; break
            R[r, y26[q]] += ((px - O[a]) * s - (e + (f if k == 3 else x)) * .25) * pv - comm
    return R


def twins(t, n=400, seed=7):
    i, j = t["i"].to_numpy(np.int64), t["j"].to_numpy(np.int64); e, x, f = MID
    R = _twins(m.O, m.Hi, m.L, m.d0, m.out, m.day, i, np.maximum(j - i, 1), t["dist"].to_numpy(float), t["kind"].to_numpy(np.int64), float((t["side"] == 1).mean()), e, x, f, m.pv, COMM, (yr(t) == 2026).astype(np.int64), n, seed)
    a, b = split(t); p = lambda real, v: float(round((1 + (v >= real).sum()) / (n + 1), 3)) if v.std() > 1 else 'no test'
    return dict(p_2021_25=p(a, R[:, 0]), p_2026=p(b, R[:, 1]), p_all=p(a + b, R.sum(1)), mean_all=round(R.sum(1).mean()))


def daily(t, p): return np.bincount(m.day[t["i"].to_numpy(np.int64)], p, m.nd)
longday = daily(RULES["LONG"](m), usd(m, RULES["LONG"](m), (0, 0, 0), 0.0))


def beta(t):
    y = daily(t, usd(m, t)); X = np.c_[np.ones(m.nd), longday]; c, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ c
    se = np.sqrt((e @ e) / (m.nd - 2) * np.linalg.inv(X.T @ X)[0, 0]); return dict(slope=round(float(c[1]), 2), left_month=round(float(c[0]) * 21), t=round(float(c[0] / se), 2) if se > 1e-6 else None)


def days_low(t, p):
    """per day: list -> (result, lowest point on the way, open losses counted)"""
    c = np.zeros(m.nd); lo = np.zeros(m.nd); d = m.day[t["i"].to_numpy(np.int64)]; w = t["worst"].to_numpy(float) * m.pv - COMM - MID[0] * TICK * m.pv
    for q in range(len(t)): k = d[q]; lo[k] = min(lo[k], c[k] + min(w[q], p[q])); c[k] += p[q]; lo[k] = min(lo[k], c[k])
    return c, lo


@njit(cache=True)
def _eval(c, lo, target, trail, soft, n, hor, seed):
    np.random.seed(seed); res = np.zeros(3); T = []
    for _ in range(n):
        x = 0.0; fl = -trail; s = 0; t = 0; done = 1
        while t < hor:
            if t % 5 == 0: s = np.random.randint(0, len(c) - 5)
            q = s + t % 5; g = c[q]; w = lo[q]
            if w <= -soft: w = -soft; g = -soft
            t += 1
            if x + w <= fl: done = 0; break
            x += g; fl = min(100.0, max(fl, x - trail))
            if x >= target: done = 2; T.append(t); break
        res[done] += 1
    return res / n, T


def ev(c, lo, sel, N=4000):
    c, lo = c[sel], lo[sel]; r, T = _eval(c, lo, 3000.0, 2000.0, 1000.0, N, 252, 3); return dict(pass_pct=round(100 * r[2]), fail_pct=round(100 * r[0]), median_days=int(np.median(T)) if len(T) else None)


def evals(t, p=None):
    p = usd(m, t) if p is None else p; live = np.arange(m.nd) >= m.day[int(t["i"].iloc[0])]; o = {}
    for nm, sel in (("2021-25", (m.days.year < 2026) & live), ("2026", m.days.year == 2026), ("all", live)):
        o[nm] = ev(*days_low(t, p), sel); y = sel[m.day[t["i"].to_numpy(np.int64)]]; o[nm]["no_edge_pass_pct"] = ev(*days_low(t[y], p[y] - p[y].mean()), sel)["pass_pct"]
    return o


if __name__ == "__main__":
    A = {}
    for r in RULES:
        t = RULES[r](m); p = usd(m, t); a = A[r] = {}
        a["twins"] = twins(t); a["beta"] = beta(t); a["without_best_10"] = round(np.sort(p)[:-10].sum()); a["without_best_10_2021_25"] = round(np.sort(p[yr(t) < 2026])[:-10].sum())
        s = t["side"].to_numpy(); a["longs"], a["shorts"] = split(t[s == 1]), split(t[s == -1])
        if r not in ("GAO", "GAO2", "NIGHT", "LONG"): a["one_bar_late"] = split(RULES[r](m, late=1))
        a["eval"] = evals(t)
        if r in CLOCKED: a["clocks"] = [split(RULES[r](m, clock=c)) for c in range(0, 60, 5)]
    # ---- neighbourhoods, shown whole
    G = {}
    for skip in (0, 1):
        for tf in (30, 60, 120, 240):
            for k in (1, 2, 3):
                for n in (10, 15, 20, 30, 40, 55, 80): G[f"donchian {n}/{n // 2} {k}N {tf}m{' skip' if skip else ''}"] = split(breakout(m, tf, n, n // 2, k, bool(skip)))
    for tf in (30, 60, 120):
        for f, s in ((20, 100), (50, 200), (100, 300)):
            G[f"MA {f}/{s} {tf}m"] = split(wanted(m, *ma_want(m, tf, f, s), 2.0)); G[f"DT {f}/{s} {tf}m"] = split(breakout(m, tf, 20, 10, 2, filt=(f, s)))
        for nm, sp in (("half", ((4, 12), (8, 24), (16, 48))), ("as is", ((8, 24), (16, 48), (32, 96))), ("double", ((16, 48), (32, 96), (64, 192)))): G[f"CTA {nm} {tf}m"] = split(wanted(m, cta_want(m, tf, sp)))
    for k in (21, 63, 126, 252): G[f"TS {k}"] = split(wanted(m, ts_want(m, (k,))))
    # ---- context only: weekdays, turn of the month, VIX
    L = RULES["LONG"](m); pl = usd(m, L); dl = m.days[m.day[L["i"].to_numpy(np.int64)]]; y = dl.year.to_numpy(); C = {}
    for w, nm in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")): q = dl.dayofweek == w; C["long " + nm] = (round(pl[q & (y < 2026)].sum()), round(pl[q & (y == 2026)].sum()), int(q.sum()))
    per = pd.Series(np.arange(m.nd), m.days); g = per.groupby(m.days.to_period("M")); rk, rv = g.cumcount().to_numpy(), g.cumcount(ascending=False).to_numpy(); tom = (rk < 3) | (rv == 0); q = tom[m.day[L["i"].to_numpy(np.int64)]]
    C["long turn of month"] = (round(pl[q & (y < 2026)].sum()), round(pl[q & (y == 2026)].sum()), int(q.sum()))
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv")); dc = v.columns[0]; v.index = pd.to_datetime(v[dc]) if v[dc].dtype == object or str(v[dc].dtype).startswith("str") else pd.to_datetime(v[dc], unit="s").dt.normalize()
    vc = v["close"] if "close" in v else v.iloc[:, -1]; prev = vc.reindex(vc.index.union(m.days)).ffill().shift(1).reindex(m.days).to_numpy(float)
    V = {}
    for r in RULES:
        t = RULES[r](m); p = usd(m, t); z = prev[m.day[t["i"].to_numpy(np.int64)]]; V[r] = {}
        for nm, lo_, hi_ in (("<15", 0, 15), ("15-20", 15, 20), ("20-25", 20, 25), (">25", 25, 999)): q = (z >= lo_) & (z < hi_); yy = yr(t); V[r][nm] = (int(q.sum()), round(p[q & (yy < 2026)].sum()), round(p[q & (yy == 2026)].sum()))
    json.dump(dict(rules=A, neighbours=G, context=C, vix=V), open(os.path.join(HERE, "attacks.json"), "w"), indent=1, default=float)
    for r in RULES:
        a = A[r]; print(f"\n{r}: twins {a['twins']} beta {a['beta']} w/o best10 {a['without_best_10']} (21-25 {a['without_best_10_2021_25']}) late {a.get('one_bar_late')} longs {a['longs']} shorts {a['shorts']}")
        print("   eval", {k: (v['pass_pct'], v['no_edge_pass_pct'], v['median_days']) for k, v in a["eval"].items()})
        if "clocks" in a: c = np.array(a["clocks"]); print("   clocks 21-25 mean", round(c[:, 0].mean()), f"${c[:,0].mean()/MO21:.0f}/mo min {c[:,0].min()} max {c[:,0].max()} positive {(c[:,0]>0).sum()}/12 | 2026 mean", round(c[:, 1].mean()), f"${c[:,1].mean()/MO26:.0f}/mo positive {(c[:,1]>0).sum()}/12")
        print("   VIX", V[r])
    print("\ncontext", C)
    for k in ("donchian", "skip", "MA", "DT", "CTA", "TS"):
        x = np.array([v for n, v in G.items() if (n.startswith("donchian") and "skip" not in n if k == "donchian" else "skip" in n if k == "skip" else n.startswith(k))]); print(k, len(x), "neighbours: 21-25 positive", (x[:, 0] > 0).sum(), "median", np.median(x[:, 0]), "| 2026 positive", (x[:, 1] > 0).sum(), "median", np.median(x[:, 1]), "| both", ((x > 0).all(1)).sum())
    for n, v in G.items():
        if n[0] != "d": print("  ", n, v)
