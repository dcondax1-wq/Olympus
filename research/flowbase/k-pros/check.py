"""k-pros: checks of the pros' pass rules on NQ 5m bars (PREREG.md). Run: python -X utf8 research/flowbase/k-pros/check.py [--smoke]"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools", "quant"))
import harness as H

SMOKE = "--smoke" in sys.argv
RNG = np.random.default_rng(1225)
COST_PTS = 1.90 / 2.0 + 2 * 0.25                       # 1 MNQ: commission + 1 tick a fill, in points


def days():
    b = H.load_bars("NQ", "5m"); b = b[b.rth]
    out = []
    for d, g in b.groupby("day"):
        if len(g) < 70 or g.seg.nunique() != 1: continue
        a = np.full((78, 5), np.nan)
        a[((g["mod"].to_numpy() - 570) // 5)] = g[["open", "high", "low", "close", "volume"]].to_numpy(float)
        out.append((d, a))
    return out[-170:] if SMOKE else out


def boot(day, val, grp, n=2000):
    """mean(val|grp=1) - mean(val|grp=0) with a day-block bootstrap."""
    ok = np.isfinite(val); day, val, grp = day[ok], val[ok], grp[ok].astype(bool)
    u, ix = np.unique(day, return_inverse=True); k = len(u)
    s = lambda m, w: np.bincount(ix[m], w[m], minlength=k)
    one = np.ones(len(val))
    S1, N1, S0, N0 = s(grp, val), s(grp, one), s(~grp, val), s(~grp, one)
    diff = S1.sum() / N1.sum() - S0.sum() / N0.sum()
    w = RNG.multinomial(k, np.ones(k) / k, size=n)
    bs = (w @ S1) / np.maximum(w @ N1, 1) - (w @ S0) / np.maximum(w @ N0, 1)
    p = min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()) + 1 / n)
    return dict(days=k, n1=int(N1.sum()), n0=int(N0.sum()), m1=S1.sum() / N1.sum(), m0=S0.sum() / N0.sum(), diff=diff,
                lo=np.quantile(bs, .025), hi=np.quantile(bs, .975), p=p)


def block(a, i, k):
    x = a[i:i + k]
    if np.isnan(x[:, 3]).any(): return np.nan, np.nan
    r = x[:, 1].max() - x[:, 2].min()
    return (abs(x[-1, 3] - x[0, 0]) / r if r > 0 else np.nan), r


def breakouts(a):
    """T3: list of (U, gross points, exit bar) in time order."""
    res, i = [], 6
    while i <= 65:                                      # signal bar closes 10:00+5 .. 15:00
        w = a[i - 6:i]; c = a[i, 3]
        if np.isnan(w).any() or np.isnan(c): i += 1; continue
        side = 1 if c > w[:, 1].max() else -1 if c < w[:, 2].min() else 0
        if not side or np.isnan(a[i + 1, 0]): i += 1; continue
        U = 2 * (w[:, 1] - w[:, 2]).mean(); e = a[i + 1, 0]; g = None; j = i + 1
        while j < 77:                                   # bar 77 opens 15:55
            hi, lo = a[j, 1], a[j, 2]
            bad = (lo <= e - U) if side == 1 else (hi >= e + U)
            good = (hi >= e + U) if side == 1 else (lo <= e - U)
            if bad: g = -U; break
            if good: g = U; break
            j += 1
        if g is None:
            x = a[77, 0] if np.isfinite(a[77, 0]) else a[76, 3]
            if np.isnan(x): break
            g = side * (x - e)
        res.append((U, g)); i = max(j, i + 1)
    return res


def main():
    D = days(); per = np.array(["B" if d.year >= 2026 else "A" for d, _ in D])
    rng = np.array([np.nanmax(a[:, 1]) - np.nanmin(a[:, 2]) for _, a in D])
    vol30 = np.array([[np.nansum(a[i:i + 6, 4]) for i in range(0, 78, 6)] for _, a in D])   # 13 half hours
    t1, t2, t3, t4 = [], [], [], []
    for k, (d, a) in enumerate(D):
        if k < 20: continue
        adr = rng[k - 20:k].mean(); base = vol30[k - 20:k].mean(0)
        for s in range(13):
            eff, r = block(a, 6 * s, 6)
            t2.append((k, 4 <= s < 11, eff, r / adr))   # s=4 -> 11:30, s=11 -> 15:00
            if 1 <= s <= 11:
                t1.append((k, vol30[k, s - 1] / base[s - 1] < 1, eff, r / adr))
                w = a[6 * s - 6:6 * s]; m = (w[:, 1] - w[:, 2]).mean(); e = a[6 * s, 0]
                for h in (3, 6, 12):
                    x = a[6 * s:6 * s + h]
                    if len(x) < h or np.isnan(x).any() or not np.isfinite(m): continue
                    for q in (1, 2, 3, 4, 6):
                        t4.append((k, s, h, q, m, ((x[:, 2].min() <= e - q * m) + 0. + (x[:, 1].max() >= e + q * m)) / 2))
        b = breakouts(a)
        if len(b) >= 3:
            f = [g > 0 for _, g in b[:2]]
            if f[0] == f[1]: t3 += [(k, f[0], g / U, 2 * (g - COST_PTS)) for U, g in b[2:]]
    R = dict(data=f"{D[0][0]:%Y-%m-%d}..{D[-1][0]:%Y-%m-%d}", days=len(D), tests={})
    def put(name, T, col, want):
        T = np.array(T, float); o = {}
        for P in "AB":
            m = per[T[:, 0].astype(int)] == P
            if m.sum() > 50: o[P] = {q: round(float(v), 4) for q, v in boot(T[m, 0], T[m, col], T[m, 1]).items()}
        o["verdict"] = "HOLDS" if len(o) == 2 and all(np.sign(x["diff"]) == want and x["p"] < .05 for x in o.values()) else "NOT SHOWN"
        R["tests"][name] = o; print(name, json.dumps(o))
    put("T1a_lowrvol_eff", t1, 2, -1); put("T1b_lowrvol_range", t1, 3, -1)
    put("T2a_midday_eff", t2, 2, -1); put("T2b_midday_range", t2, 3, -1)
    put("T3_paid_U", t3, 2, 1)
    T = np.array(t3, float)
    R["T3_net_usd_per_trade_1MNQ"] = {f"{P}_{n}": round(float(T[(per[T[:, 0].astype(int)] == P) & (T[:, 1] == v), 3].mean()), 2)
                                      for P in "AB" for n, v in (("after_two_paid", 1), ("after_two_unpaid", 0))
                                      if ((per[T[:, 0].astype(int)] == P) & (T[:, 1] == v)).any()}
    T = np.array(t4, float)
    R["T4_stop_touched_pct"] = {P: {f"{q}x": {f"{h * 5}m": round(100 * float(T[(per[T[:, 0].astype(int)] == P) & (T[:, 2] == h) & (T[:, 3] == q), 5].mean()), 1)
                                for h in (3, 6, 12)} for q in (1, 2, 3, 4, 6)} for P in "AB" if (per[T[:, 0].astype(int)] == P).any()}
    L = T[(T[:, 0] >= len(D) - 60) & (T[:, 2] == 3) & (T[:, 3] == 1)]
    R["T4_5m_range_pts_last60d"] = {f"{(570 + 30 * s) // 60}:{(570 + 30 * s) % 60:02d}": round(float(np.median(L[L[:, 1] == s, 4])), 1) for s in range(1, 12)}
    print(json.dumps({k: v for k, v in R.items() if k != "tests"}, indent=1))
    if not SMOKE: json.dump(R, open(os.path.join(HERE, "check.json"), "w"), indent=1)


main()
