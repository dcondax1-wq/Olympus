"""d-nqflow power study (PREREG.md). No flow rule is run: random entries only, on price-only data/NQ_1m.csv.
    python -X utf8 research/flowbase/d-nqflow/power.py [--smoke]      writes power.json
"""
from __future__ import annotations
import json, math, os, sys, time
from statistics import NormalDist
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "orderflow"))
import of_lab as L  # noqa: E402

SMOKE = "--smoke" in sys.argv
NS = 400 if SMOKE else 4000                    # simulated years per cell
YEAR = 265
N = NormalDist()
T = L.TICK

# rule -> (shape, trades a session or None, where the rate comes from)
SM, PX, NO = "5m smoke run, 89 sessions", "1m volume proxy, 247 sessions", "unknown: no honest rate exists"
RULES = {"S01": ("2R_5m_ext", 53 / 89, SM), "S02": ("2R_bar", None, NO), "S03": ("2R_5m_bar", 89 / 89, SM), "S04": ("2R_5m_bar", 76 / 89, SM),
         "S05": ("2R_5m_ext", 44 / 89, SM), "S06": ("hold5", None, NO), "S07": ("2R_3m", None, NO), "S08": ("2R_5m_ext", None, NO),
         "S09": ("2R_bar", None, NO), "S10": ("2R_5m_ext", 16 / 89, SM), "S11": ("ib_mid", 12 / 89, SM),
         "D01": ("2R_15m_ext", 110 / 247, PX), "D02": ("2R_15m_ext", None, NO), "D03": ("2R_5m_ext", 171 / 247, PX), "D04": ("2R_15m_ext", None, NO),
         "D05": ("last25", 184 / 247, PX), "D06": ("2R_15m_ext", 215 / 247, PX), "D07": ("half_back", None, NO), "D08": ("2R_5m_ext", 64 / 247, PX),
         "D09": ("2R_5m_ext", 29 / 247, PX), "D10": ("hold10", 159 / 247, PX), "D11": ("2R_5m_bar", 92 / 247, PX), "D12": ("hold10", None, NO)}
PUB = {"S01": (22.6, .54), "S03": (36.0, 1.10), "S04": (25.0, .52), "S05": (36.4, 1.07), "S10": (25.0, .68), "S11": (41.7, .82), "D01": (41.8, 1.18),
       "D03": (35.7, 1.04), "D05": (31.5, .73), "D06": (45.6, 1.26), "D08": (39.1, .86), "D09": (24.1, .57), "D10": (40.3, .82), "D11": (34.8, .88)}
BOOK = {"S06", "S07", "S08", "S09"}
N_VAR = {"S": 33, "D": 36}


def days_1m():
    x = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    hm, dd, wd = L._hm(x["time"].to_numpy(np.int64))
    k = L._rth(hm) & (wd < 5)
    x, hm, dd = x[k].reset_index(drop=True), hm[k], dd[k]
    out = []
    for d, ix in pd.Series(np.arange(len(x))).groupby(dd):
        ix = ix.to_numpy()
        if len(ix) < 385:
            continue
        a = [x[c].to_numpy(float)[ix] for c in ("open", "high", "low", "close", "volume")]
        z = np.zeros(len(ix))
        out.append(L.Day(d, "NQ", 1, hm[ix], x["time"].to_numpy(np.int64)[ix], *a, z, a[3], z))
    return out


def ext(D, i, s, w):
    lo = max(0, i - w + 1)
    return D.l[lo:i + 1].min() - T if s > 0 else D.h[lo:i + 1].max() + T


def one(D, shape, r):
    """A random entry with the geometry of `shape` (side random unless the geometry fixes it)."""
    s = 1 if r.random() < 0.5 else -1
    i = int(r.integers(30, 331))                                            # 10:00..15:00
    if shape.startswith("2R"):
        if shape == "2R_5m_bar":
            i = i // 5 * 5 + 4
        w = {"2R_5m_ext": 5, "2R_5m_bar": 5, "2R_bar": 1, "2R_3m": 3, "2R_15m_ext": 15}[shape]
        return L.sim(D, i, s, ext(D, i, s, w), ("R", 2.0), None)
    if shape in ("hold5", "hold10"):
        return L.sim(D, i, s, ext(D, i, s, 5), None, 5 if shape == "hold5" else 10)
    if shape == "last25":
        return L.sim(D, 359, s, ext(D, 359, s, 30), None, None)
    if shape == "half_back":                                                # fade a sizeable 5-minute move, target half of it
        i = max(i, 65)
        r5 = D.c[i] - D.c[i - 5]
        sg = np.std(np.diff(D.c[i - 60:i]))
        if sg <= 0 or abs(r5) < 1.5 * sg * math.sqrt(5):
            return None
        s = -int(np.sign(r5))
        return L.sim(D, i, s, ext(D, i, s, 5), ("px", D.c[i] - 0.5 * r5), None)
    if shape == "ib_mid":                                                   # near an edge of the first hour, target its middle
        hi, lo = D.h[:60].max(), D.l[:60].min()
        i = int(r.integers(60, 271))                                        # minute first, then accept: picking the day first would
        if min(abs(D.c[i] - hi), abs(D.c[i] - lo)) >= .1 * (hi - lo):       # over-weight minutes that left the edge fast (look-ahead)
            return None
        mid = round((hi + lo) / 2 / T) * T
        s = -1 if D.c[i] > mid else 1
        return L.sim(D, i, s, ext(D, i, s, 5), ("px", mid), None)


def pool(D, shape, n, seed=5):
    r = np.random.default_rng(seed)
    out, k = [], 0
    while len(out) < n and k < 40 * n:
        k += 1
        t = one(D[int(r.integers(len(D)))], shape, r)
        if t:
            out.append(t["usd"])
    return np.array(out)


def tilt(x, pf):
    """Win share that makes the true profit factor `pf`, keeping the simulated win and loss sizes."""
    w, l = x[x > 0], -x[x <= 0]
    q = pf * l.mean() / (w.mean() + pf * l.mean())
    mean = q * w.mean() - (1 - q) * l.mean()
    var = q * (w ** 2).mean() + (1 - q) * (l ** 2).mean() - mean ** 2
    return q, mean, math.sqrt(var)


def draw(x, q, size, r):
    w, l = x[x > 0], x[x <= 0]
    return np.where(r.random(size) < q, r.choice(w, size), r.choice(l, size))


def need(mean, sd, alpha, power=0.8):
    return math.ceil(((N.inv_cdf(1 - alpha) + N.inv_cdf(power)) * sd / mean) ** 2)


def pfs(u, ax=-1):
    g = np.where(u > 0, u, 0).sum(ax); b = -np.where(u < 0, u, 0).sum(ax)
    return np.where(b > 0, g / np.maximum(b, 1e-9), np.where(g > 0, 99.0, 0.0))


def years(x, pf, rate, nd, r, ns=NS):
    q, _, _ = tilt(x, pf)
    return np.where(r.random((ns, nd)) < rate, draw(x, q, (ns, nd), r), 0.0)


def psr(u, nvar):
    n = u.shape[1]; m = u.mean(1); s = u.std(1, ddof=1); s = np.where(s > 0, s, 1); sr = m / s
    z = (u - m[:, None]) / s[:, None]
    sk, ku = (z ** 3).mean(1), (z ** 4).mean(1)
    g = 0.5772156649
    s0 = 0 if nvar == 1 else math.sqrt(1 / n) * ((1 - g) * N.inv_cdf(1 - 1 / nvar) + g * N.inv_cdf(1 - 1 / (nvar * math.e)))
    v = (sr - s0) * math.sqrt(n - 1) / np.sqrt(np.maximum(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    return v                                                                 # DSR >= 0.95 <=> v >= 1.645


def gates(u, null_mean, nvar):
    """Upper bounds: ES and neighbour checks left out. null_mean / sd = random entries of the same shape (the placebo)."""
    nd = u.shape[1]; h = nd // 2
    ntr = (u != 0).sum(1)
    sd = np.sqrt((u ** 2).sum(1) / np.maximum(ntr, 1))
    plz = (u.sum(1) - ntr * null_mean) / np.maximum(sd * np.sqrt(np.maximum(ntr, 1)), 1e-9)
    plac = plz >= 1.645
    # windows by session count, newest last: FRESH 42, Jul1-Oct16 76, 2026H1 123 (as in the proxy file), the rest 2025
    W = [u[:, :h], u[:, h:], u[:, nd - 42:], u[:, nd - 118:nd - 42], u[:, nd - 241:nd - 118]]
    surv_p = np.all([(w.sum(1) > 0) & (pfs(w) >= 1.15) for w in W], axis=0)
    net = u.sum(1)
    mon = np.stack([u[:, a:a + 21].sum(1) for a in range(0, nd, 21)], 1).max(1)
    ms = (net > 0) & (mon <= 0.40 * net)
    pw = ntr / (nd / 5)
    freq = (pw >= 2) & (pw <= 4)
    surv = surv_p & plac & (psr(u, nvar) >= 1.645) & ms
    cg = (net > 0) & np.all([w.sum(1) > 0 for w in W[3:]], axis=0) & plac & (psr(u, 1) >= 1.645) & ms
    return dict(survivor=round(100 * float((surv & freq).mean()), 1), survivor_no_freq=round(100 * float(surv.mean()), 1), cg1=round(100 * float(cg.mean()), 1),
                windows=round(100 * float(surv_p.mean()), 1), dsr=round(100 * float((psr(u, nvar) >= 1.645).mean()), 1), freq=round(100 * float(freq.mean()), 1))


def main():
    t0 = time.time()
    D = days_1m()
    shapes = sorted({v[0] for v in RULES.values()})
    pools = {s: pool(D, s, 600 if SMOKE else 6000) for s in shapes}
    out = dict(days_1m=len(D), year=YEAR, shapes={}, rules={}, luck={}, checks={}, belief={})
    for s, x in pools.items():
        w, l = x[x > 0], -x[x <= 0]
        rec = dict(n=len(x), random_pf=round(w.sum() / l.sum(), 2), random_win=round(100 * len(w) / len(x), 1), random_mean=round(x.mean(), 1),
                   avg_win=round(w.mean(), 0), avg_loss=round(l.mean(), 0))
        for pf in (1.15, 1.3, 1.5):
            q, m, sd = tilt(x, pf)
            rec[f"pf{pf}"] = dict(win=round(100 * q, 1), mean=round(m, 1), sd=round(sd, 0), n5=need(m, sd, .05), n23=need(m, sd, .05 / 23), n5rules=need(m, sd, .05 / 5))
        out["shapes"][s] = rec
    r = np.random.default_rng(1225)
    # check of the formula: simulated power of the one-sided t test at the computed n
    for s in ("2R_5m_ext", "hold10", "ib_mid", "last25"):
        q, m, sd = tilt(pools[s], 1.3)
        for a in (.05, .05 / 23):
            n = need(m, sd, a)
            tt = {}
            for pf in (1.0, 1.3):
                qq = tilt(pools[s], pf)[0]
                hit = tot = 0
                for _ in range(4):
                    u = draw(pools[s], qq, (NS // 4, n), r)
                    hit += (u.mean(1) / u.std(1, ddof=1) * math.sqrt(n) >= N.inv_cdf(1 - a)).sum(); tot += len(u)
                tt[pf] = round(100 * hit / tot, 1)
            out["checks"][f"{s} a={a:.4f} n={n}"] = dict(power_pf13=tt[1.3], false_pf10=tt[1.0])
    for k, (s, rate, src) in RULES.items():
        x = pools[s]; q = out["shapes"][s]["pf1.3"]
        rec = dict(shape=s, rate=None if rate is None else round(rate, 3), src=src, n5=q["n5"], n23=q["n23"])
        rt = rate or 1.0
        rec["best_case"] = rate is None
        if k in PUB:                                                         # same pool, wins rescaled to the published win / loss size ratio
            wr, p0 = PUB[k][0] / 100, PUB[k][1]
            ratio = p0 * (1 - wr) / wr
            y = np.where(x > 0, x * ratio * -x[x <= 0].mean() / x[x > 0].mean(), x)
            _, my, sy = tilt(y, 1.3)
            rec["wl_sim"], rec["wl_pub"] = round(float(x[x > 0].mean() / -x[x <= 0].mean()), 2), round(ratio, 2)
            rec["n5_pubshape"], rec["ses_n5_pubshape"] = need(my, sy, .05), math.ceil(need(my, sy, .05) / rt)
        for a in ("n5", "n23"):
            rec["ses_" + a] = math.ceil(q[a] / rt)
            rec["yrs_" + a] = round(q[a] / rt / 252, 1)
        rec["ses_n5_slow"] = None if rate else math.ceil(q["n5"] / .25)
        yr = 0 if k in BOOK else YEAR
        rec["year_sessions"] = yr
        ntr = rt * YEAR
        _, m, sd = tilt(x, 1.3)
        rec["power_year"] = {b: round(100 * (1 - N.cdf(N.inv_cdf(1 - a) - m / sd * math.sqrt(ntr))), 0) if yr else 0
                             for b, a in (("alone", .05), ("of23", .05 / 23))}
        lo, hi = 1.0, 6.0                                                    # smallest true PF one year can tell (80%, alone)
        for _ in range(40):
            mid = (lo + hi) / 2
            _, m2, s2 = tilt(x, mid)
            lo, hi = (lo, mid) if need(max(m2, 1e-9), s2, .05) <= ntr else (mid, hi)
        rec["min_pf_year"] = round(hi, 2) if yr else None
        rec["gate"] = {}
        for pf in (1.0, 1.3, 1.5):
            u = years(x, pf, min(rt, .999), YEAR, r)
            rec["gate"][str(pf)] = gates(u, x.mean(), N_VAR[k[0]])
            v = pfs(u)
            rec["gate"][str(pf)]["pf_seen"] = [round(float(np.percentile(v, z)), 2) for z in (5, 50, 95)]
            rec["gate"][str(pf)]["seen_13"] = round(100 * float((v >= 1.3).mean()), 0)
        kill = rec["gate"]["1.3"]["pf_seen"][0]                              # a true 1.3 ends the year below this 5% of the time
        rec["kill_pf"] = kill
        rec["kill_noedge"] = round(100 * float((pfs(years(x, 1.0, min(rt, .999), YEAR, r)) < kill).mean()), 0)
        rec["kill_random"] = round(100 * float((pfs(years(x, float(x[x > 0].sum() / -x[x <= 0].sum()), min(rt, .999), YEAR, r)) < kill).mean()), 0)
        out["rules"][k] = rec
    # luck: what a year shows when nothing is real, all testable rules together (independent, so slightly pessimistic)
    ks = [k for k in RULES if k not in BOOK]
    best, cnt, sig = [], [], []
    U = {k: years(pools[RULES[k][0]], 1.0, min(RULES[k][1] or 1.0, .999), YEAR, r, NS // 4) for k in ks}
    V = np.stack([pfs(U[k]) for k in ks], 1)
    Z = np.stack([U[k].sum(1) / np.sqrt((U[k] ** 2).sum(1)) for k in ks], 1)
    out["luck"] = dict(rules=len(ks), pf13_or_more_mean=round(float((V >= 1.3).sum(1).mean()), 1), p_any_pf13=round(100 * float((V >= 1.3).any(1).mean()), 0),
                       p_any_sig5=round(100 * float((Z >= 1.645).any(1).mean()), 0), best_pf_median=round(float(np.median(V.max(1))), 2))
    for prior in (.05, .2):
        for nm in ("alone", "of23"):
            a = .05 if nm == "alone" else .05 / 23
            pw = np.mean([out["rules"][k]["power_year"][nm] / 100 for k in ks])
            out["belief"][f"prior {int(prior * 100)}% {nm}"] = dict(mean_power=round(100 * float(pw), 0), real_if_pass=round(100 * prior * pw / (prior * pw + (1 - prior) * a), 0))
    out["seconds"] = round(time.time() - t0)
    out = json.loads(json.dumps(out, default=float))
    json.dump(out, open(os.path.join(HERE, "power_smoke.json" if SMOKE else "power.json"), "w"), indent=1)
    print(out["days_1m"], out["seconds"], "s")
    for s, v in out["shapes"].items():
        print(s, v)
    print(out["checks"]); print(out["luck"]); print(out["belief"])
    for k, v in out["rules"].items():
        g = v["gate"]
        print("  W/L", v.get("wl_sim"), v.get("wl_pub"), "n5pub", v.get("n5_pubshape"), v.get("ses_n5_pubshape"), "kill", v["kill_pf"], v["kill_noedge"], v["kill_random"], "luck13", g["1.0"]["seen_13"])
        print(k, v["shape"], v["rate"], "n5", v["n5"], "n23", v["n23"], "ses", v["ses_n5"], v["ses_n23"], "slow", v["ses_n5_slow"], "pw", v["power_year"], "minPF", v["min_pf_year"],
              "| gate13", g["1.3"]["survivor"], g["1.3"]["survivor_no_freq"], g["1.3"]["cg1"], "freq", g["1.3"]["freq"], "| 1.5", g["1.5"]["survivor_no_freq"], g["1.5"]["cg1"], "| 1.0", g["1.0"]["survivor_no_freq"], g["1.0"]["cg1"], "seen", g["1.0"]["pf_seen"], g["1.3"]["pf_seen"])


if __name__ == "__main__":
    main()
