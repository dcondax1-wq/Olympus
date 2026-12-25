"""d-nqflow base rates (PREREG.md). Description only, no strategy.
    python -X utf8 research/flowbase/d-nqflow/base.py [--smoke]     needs data/pc_days (see RESULT.md 'Rerun'); writes base.json
"""
from __future__ import annotations
import json, math, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "orderflow"))
import of_lab as L  # noqa: E402

SMOKE = "--smoke" in sys.argv
NB = 400 if SMOKE else 4000
COST = 1.45                                     # points a round trip on one MNQ: $1.90 / $2 + 2 ticks
HRS = np.repeat(np.arange(7), [6, 12, 12, 12, 12, 12, 12])      # clock hours 9..15 of the 78 RTH bars
DROP = {"2026-09-11", "2026-09-14"}        # contract change at 00:00 ET on 09-11 (+299 pts): bad overnight / prior-day levels, not graded
FIX1555 = {"2026-07-24", "2026-08-21", "2026-09-18", "2026-10-02", "2026-10-23", "2026-11-20"}  # recorder's 15:55 bar is off: prices from NQ_5m
if "--fix-all" in sys.argv:
    FIX1555 = None                          # check: every session's 15:55 bar from NQ_5m (prints, writes nothing)
HNAME = ["09:30", "10", "11", "12", "13", "14", "15"]


def nq5():
    x = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time")
    hm, dd, wd = L._hm(x["time"].to_numpy(np.int64))
    x["hm"], x["day"], x["wd"] = hm, dd, wd
    et = pd.to_datetime(x["time"], unit="s", utc=True).dt.tz_convert(L.ET)
    x["sess"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")         # 18:00 ET starts the next session
    return x


def long_sessions(x):
    out = []
    for s, g in x.groupby("sess", sort=True):
        r = g[(g.hm >= 930) & (g.hm <= 1559) & (g.day == s)]
        if len(r) != 78 or r.wd.iloc[0] > 4:
            continue
        on = g[(g.hm >= 1800) | (g.hm < 930)]
        a = {k: r[n].to_numpy(float) for k, n in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}
        out.append(dict(date=s, **a, f=a["c"] - a["o"], onh=on.high.max(), onl=on.low.min(), rh=a["h"].max(), rl=a["l"].min(), off=0.0))
    return out


def flow_sessions(x):
    base = os.path.join(ROOT, "data", "pc_days")
    fr = []
    for d in sorted(os.listdir(base)):
        p = os.path.join(base, d, "of", "NQ_bars5m.csv.gz")
        if os.path.exists(p):
            fr.append(pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell"]))
    b = pd.concat(fr).drop_duplicates("t").sort_values("t")
    hm, dd, wd = L._hm(b["t"].to_numpy(np.int64))
    b["hm"], b["day"] = hm, dd
    b["sess"] = (pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert(L.ET) + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    b = b.merge(x[["time", "close"]].rename(columns={"time": "t"}), on="t", how="left")
    b["off"] = b.c - b.close
    out = []
    for D in L.load_smoke():
        g = b[b.sess == D.date]
        r = g[(g.hm >= 930) & (g.hm <= 1559)]
        off = float(r.off.median())
        on = g[(g.hm >= 1800) | (g.hm < 930)]
        src = "flow"
        if len(on) >= 150:
            adj = off - float(on.off.median())
            onh, onl = on.h.max() + adj, on.l.min() + adj
        else:
            q = x[(x.sess == D.date) & ((x.hm >= 1800) | (x.hm < 930))]
            onh, onl, src = q.high.max() + off, q.low.min() + off, "NQ_5m"
        if FIX1555 is None or D.date in FIX1555:
            q = x[(x.sess == D.date) & (x.hm == 1555)].iloc[0]
            D.h, D.l, D.c = D.h.copy(), D.l.copy(), D.c.copy()
            for a, k in ((D.h, "high"), (D.l, "low"), (D.c, "close")):
                a[77] = q[k] + off
        out.append(dict(date=D.date, o=D.o, h=D.h, l=D.l, c=D.c, v=D.vol, f=D.d, onh=onh, onl=onl, rh=D.h.max(), rl=D.l.min(), off=off, on_src=src))
    return out


def regimes():
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))[["date", "close"]].rename(columns={"close": "x"})
    g = pd.read_csv(os.path.join(ROOT, "data", "GEX_1d.csv"))[["date", "gex"]].rename(columns={"gex": "x"})
    out = []
    for z in (v, g):
        z = z.sort_values("date").reset_index(drop=True)
        z["hi"] = (z.x > z.x.rolling(252, min_periods=120).median().shift(1)).astype(float)
        out.append(z)
    return out


def prior(z, d):
    i = int(np.searchsorted(z.date.to_numpy(str), d)) - 1                    # last row strictly before d
    return float(z.hi.iloc[i]) if i >= 120 else np.nan


def events(S, prev_all=None):
    """One row per RTH bar 09:30..15:25 and per direction of its flow. S = sessions in order. prev_all = true prior RTH H/L by date."""
    vix, gex = regimes()
    rows = []
    for n in range(5, len(S)):
        D, H = S[n], S[max(0, n - 10):n]
        rg = np.stack([x["h"] - x["l"] for x in H]); ff = np.stack([x["f"] for x in H])
        U = np.array([rg[:, HRS == k].mean() for k in range(7)])[HRS]
        sd = np.array([math.sqrt((ff[:, HRS == k] ** 2).mean()) for k in range(7)])[HRS]
        o, h, l, c, z = D["o"], D["h"], D["l"], D["c"], D["f"] / sd
        cumr = np.maximum.accumulate(h) - np.minimum.accumulate(l)
        avg = np.mean([np.maximum.accumulate(x["h"]) - np.minimum.accumulate(x["l"]) for x in H], axis=0)
        P = (prev_all or {}).get(D["date"])
        if P is None:
            P = (S[n - 1]["rh"] + D["off"] - S[n - 1]["off"], S[n - 1]["rl"] + D["off"] - S[n - 1]["off"])
        vh, gh = prior(vix, D["date"]), prior(gex, D["date"])
        for i in range(0, 72):                                               # opens 09:30..15:25
            s = 1 if z[i] > 0 else -1
            pc = o[0] if i == 0 else c[i - 1]
            lv = [("PD", P[0] if s > 0 else P[1]), ("ON", D["onh"] if s > 0 else D["onl"])]
            if i:
                lv.append(("DAY", h[:i].max() if s > 0 else l[:i].min()))
            u = U[i]
            ext = h[i] if s > 0 else l[i]
            brk = [k for k, q in lv if (c[i] - q) * s > 0 and (pc - q) * s <= 0]
            tch = [k for k, q in lv if (c[i] - q) * s <= 0 and (ext - q) * s >= -0.1 * u]
            ahead = [(q - c[i]) * s for _, q in lv if (q - c[i]) * s >= 0]
            dist = min(ahead) / u if ahead else np.nan
            if brk:
                pl, ty = "BREAK", brk[0]
            elif tch:
                pl, ty = "TOUCH", tch[0]
            else:
                pl, ty = ("AIR" if not ahead else "NEAR" if dist <= 1 else "MID" if dist <= 3 else "FAR"), ""
            ref = o[i + 1]
            up = (h[i + 1:] - ref) * s if s > 0 else (ref - l[i + 1:])
            dn = (ref - l[i + 1:]) if s > 0 else (h[i + 1:] - ref)
            a, b = up >= u, dn >= u
            ka = int(np.argmax(a)) if a.any() else 999
            kb = int(np.argmax(b)) if b.any() else 999
            if ka == kb == 999:
                m = (c[-1] - ref) * s
                y, how, pts = (1.0 if m > 0 else 0.0 if m < 0 else 0.5), "close", m
            elif ka == kb:
                y, how, pts = 0.5, "both", 0.0
            else:
                y, how = (1.0, "hit") if ka < kb else (0.0, "hit")
                pts = u if y else -u
            m30 = (c[min(i + 6, 77)] - ref) * s
            day = (c[i] - o[0]) * s / cumr[i] if cumr[i] > 0 else 0.0
            rows.append((D["date"], n, i, HRS[i], s, z[i], pl, ty, dist, u, y, how, pts, m30,
                         "WITH" if day >= .6 else "AGAINST" if day <= -.6 else "BALANCED", vh, gh, float(cumr[i] > avg[i])))
    return pd.DataFrame(rows, columns="date n i hr s z pl ty dist u y how pts m30 dayt vix gex wide".split())


# ---------------------------------------------------------------- day-clustered estimates
def _daysum(e, days, col="y"):
    g = e.groupby("date")[col].agg(["sum", "count"]).reindex(days, fill_value=0)
    return g["sum"].to_numpy(float), g["count"].to_numpy(float)


def _boot(days, seed=1225):
    r = np.random.default_rng(seed)
    return r.multinomial(len(days), np.full(len(days), 1 / len(days)), NB).astype(float)


def _p(z):
    return math.erfc(abs(z) / math.sqrt(2)) if np.isfinite(z) else 1.0


def cell(e, days, W, null=0.5):
    s, n = _daysum(e, days)
    if n.sum() < 10:
        return dict(n=int(n.sum()), days=int((n > 0).sum()))
    p = s.sum() / n.sum()
    bs = (W @ s) / np.maximum(W @ n, 1)
    se = bs.std(ddof=1)
    nv = math.sqrt(max(p * (1 - p), 1e-9) / n.sum())
    m30 = _daysum(e, days, "m30")[0]
    pts = _daysum(e, days, "pts")[0]
    bp = (W @ pts) / np.maximum(W @ n, 1)
    u = float(e.u.mean())
    return dict(n=int(n.sum()), days=int((n > 0).sum()), p=round(100 * p, 1), lo=round(100 * np.percentile(bs, 2.5), 1),
                hi=round(100 * np.percentile(bs, 97.5), 1), se=round(100 * se, 2), se_naive=round(100 * nv, 2), deff=round((se / nv) ** 2, 2),
                n_eff=int(n.sum() / (se / nv) ** 2), mde=round(280 * se, 1), pval=float(_p((p - null) / se)), be=round(50 + 100 * COST / (2 * u), 1),
                u=round(u, 1), m30=round(m30.sum() / n.sum(), 2), pts=round(pts.sum() / n.sum(), 2),
                usd_net=round(2 * (pts.sum() / n.sum() - COST), 2),
                usd_lo=round(2 * (np.percentile(bp, 2.5) - COST), 2), usd_hi=round(2 * (np.percentile(bp, 97.5) - COST), 2))


def diff(a, b, days, W):
    sa, na = _daysum(a, days); sb, nb = _daysum(b, days)
    d = sa.sum() / na.sum() - sb.sum() / nb.sum()
    bs = (W @ sa) / np.maximum(W @ na, 1) - (W @ sb) / np.maximum(W @ nb, 1)
    se = bs.std(ddof=1)
    return dict(n_a=int(na.sum()), n_b=int(nb.sum()), p_a=round(100 * sa.sum() / na.sum(), 1), p_b=round(100 * sb.sum() / nb.sum(), 1),
                diff=round(100 * d, 1), lo=round(100 * np.percentile(bs, 2.5), 1), hi=round(100 * np.percentile(bs, 97.5), 1),
                se=round(100 * se, 2), mde=round(280 * se, 1), pval=float(_p(d / se)))


def tables(e, days, W, zc=1.0):
    hv = e[e.z.abs() >= zc]; ex = hv[hv.pl.isin(["BREAK", "TOUCH"])]
    lt = e[(e.z.abs() < 1.0) & e.pl.isin(["BREAK", "TOUCH"])]
    P = {"P1 heavy flow into an extreme": cell(ex, days, W), "P2 heavy minus light flow, same places": diff(ex, lt, days, W),
         "P3 buying at highs": cell(ex[ex.s > 0], days, W), "P4 selling at lows": cell(ex[ex.s < 0], days, W),
         "P5 BREAK minus TOUCH": diff(ex[ex.pl == "BREAK"], ex[ex.pl == "TOUCH"], days, W),
         "P6 at an extreme minus elsewhere": diff(ex, hv[~hv.pl.isin(["BREAK", "TOUCH"])], days, W)}
    C = {}
    for k in range(7):
        C[f"hour {HNAME[k]} | extreme"] = cell(ex[ex.hr == k], days, W)
    for q in ("BREAK", "TOUCH", "NEAR", "MID", "FAR", "AIR"):
        C[f"place {q}"] = cell(hv[hv.pl == q], days, W)
    for q in ("WITH", "BALANCED", "AGAINST"):
        C[f"day so far {q} | extreme"] = cell(ex[ex.dayt == q], days, W)
    for col, nm in (("vix", "VIX"), ("gex", "gamma"), ("wide", "day range")):
        for v, t in ((1.0, "high"), (0.0, "low")):
            C[f"{nm} {t} | extreme"] = cell(ex[ex[col] == v], days, W)
    for q in ("DAY", "PD", "ON"):
        C[f"level {q} | extreme"] = cell(ex[ex.ty == q], days, W)
    for k in range(7):
        for q in ("BREAK", "TOUCH"):
            C[f"hour {HNAME[k]} | {q}"] = cell(ex[(ex.hr == k) & (ex.pl == q)], days, W)
    for k in range(7):
        C[f"hour {HNAME[k]} | all heavy flow"] = cell(hv[hv.hr == k], days, W)
    return P, C


def main():
    t0 = time.time()
    x = nq5()
    if SMOKE:
        x = x[x.sess >= "2026-05-01"]
    F = flow_sessions(x)
    e = events(F)
    e = e[~e.date.isin(DROP)].reset_index(drop=True)
    days = sorted(e.date.unique()); W = _boot(days)
    P, C = tables(e, days, W)
    P15, _ = tables(e, days, W, 1.5)
    LS = long_sessions(x)
    le = events(LS)
    ld = sorted(le.date.unique()); LW = _boot(ld)
    ls = le[(le.z.abs() >= 1) & le.pl.isin(["BREAK", "TOUCH"])]
    inw = ls.date.isin(days)
    Lg = {"L1 strong bar at an extreme, all years": cell(ls, ld, LW), "L2 the flow sessions minus the rest": diff(ls[inw], ls[~inw], ld, LW)}
    yr = {y: cell(g, ld, LW) for y, g in ls.groupby(ls.date.str[:4])}
    LP, LC = tables(le, ld, LW)
    # after-the-look extras (not in PREREG, no p-value claims): what the delta adds to the price bar, and sessions needed for a 5-point answer
    k2 = e.merge(le[["date", "i", "s", "z"]].rename(columns={"s": "ps", "z": "pz"}), on=["date", "i"], how="left")
    k2["price_strong"] = (k2.pz.abs() >= 1) & (k2.ps == k2.s)
    kx = k2[k2.pl.isin(["BREAK", "TOUCH"])]
    h1, h0 = kx[kx.z.abs() >= 1], kx[kx.z.abs() < 1]
    X = {"share of heavy-flow bars that are also strong price bars": round(100 * float(h1.price_strong.mean()), 0),
         "heavy flow + strong price": cell(h1[h1.price_strong], days, W), "heavy flow, weak price": cell(h1[~h1.price_strong], days, W),
         "strong price, light flow": cell(h0[h0.price_strong], days, W),
         "sessions for a 5-point answer": {k: int(math.ceil(len(days) * (v["mde"] / 5) ** 2)) for k, v in {**P, **C}.items() if "mde" in v}}
    tests = {**{k: v["pval"] for k, v in P.items()}, **{k: v["pval"] for k, v in C.items() if "pval" in v}, **{k: v["pval"] for k, v in Lg.items()}}
    o = sorted(tests, key=tests.get); m = len(tests)
    q, run = {}, 1.0
    for r in range(m, 0, -1):
        run = min(run, tests[o[r - 1]] * m / r); q[o[r - 1]] = round(run, 3)
    hv = e[e.z.abs() >= 1]
    out = dict(sessions=len(F), first=F[0]["date"], last=F[-1]["date"], graded=len(days), dropped=sorted(DROP), bars=len(e), heavy=len(hv),
               both=int((e.how == "both").sum()), by_close=int((hv.how == "close").sum()), on_from_nq5=sum(f["on_src"] != "flow" for f in F),
               roll_shifts=[(b["date"], round(b["off"] - a["off"], 2)) for a, b in zip(F, F[1:]) if abs(b["off"] - a["off"]) > 5],
               vix_hi_days=int(e.groupby("date").vix.first().sum()), gex_hi_days=int(e.groupby("date").gex.first().sum()),
               corr_z_price=round(float(np.corrcoef(e.z * e.s * e.s, e.m30 * e.s)[0, 1]), 3),
               primary=P, primary_z15=P15, cells=C, long=Lg, long_years=yr, long_sessions=len(ld), long_primary=LP, long_cells=LC, q=q, n_tests=m, extra=X,
               seconds=round(time.time() - t0))
    if FIX1555 is not None:
        json.dump(out, open(os.path.join(HERE, "base_smoke.json" if SMOKE else "base.json"), "w"), indent=1)
    show = "n days p lo hi se deff n_eff mde be pts usd_net pval".split()
    print({k: v for k, v in out.items() if not isinstance(v, dict)}); print(X)
    for nm, T in (("PRIMARY", P), ("z1.5", P15), ("CELLS", C), ("LONG", Lg), ("YEARS", yr), ("LONG PRIMARY", LP), ("LONG CELLS", LC)):
        print("==", nm)
        for k, v in T.items():
            print(f"{k:42s}", " ".join(f"{a}={v[a]:.3g}" if a == "pval" else f"{a}={v[a]}" for a in (show if "p" in v or "diff" not in v else v) if a in v),
                  "q=%s" % q.get(k) if nm in ("PRIMARY", "CELLS", "LONG") else "")


if __name__ == "__main__":
    main()
