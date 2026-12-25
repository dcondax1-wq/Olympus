"""Flow base lane k-options: the six pre-registered questions of PREREG.md (commit 61f45e5c). Paper research only.
-> results.json, results.md, trades_R*_NQ/ES.csv     python -X utf8 research/flowbase/k-options/run.py [--smoke]"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402

SMOKE = "--smoke" in sys.argv
END = "2026-12-23"
PER = [("2021-25", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec23", "2026-10-17", END)]
OUT = {"prereg": "61f45e5c", "smoke": SMOKE}


class G:
    """day x minute-of-day grids: open price (back-adjusted), true-price divisor."""
    def __init__(s, sym):
        s.sym = sym
        b = H.load_bars(sym, "5m")
        ro = json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]
        sw, gap = np.array([int(r["switch_t"]) for r in ro]), np.array([float(r["gap"]) for r in ro])
        o = np.argsort(sw); sw, gap = sw[o], gap[o]
        later = np.r_[np.cumsum(gap[::-1])[::-1], 0.0]
        off = later[np.searchsorted(sw, b["t"].to_numpy(), side="right")]
        f = pd.DataFrame({"open": b["open"].values, "high": b["high"].values, "low": b["low"].values, "t": b["t"].values,
                          "true": b["open"].values - off}, index=pd.MultiIndex.from_arrays([b["day"].values, b["mod"].values]))
        f = f[~f.index.duplicated()]
        s.P = {c: f[c].unstack() for c in f}
        s.days = s.P["open"].index
        d1 = H.load_bars(sym, "1d")
        d1 = d1[~d1["day"].duplicated()]
        tr = pd.concat([d1.high - d1.low, (d1.high - d1.close.shift()).abs(), (d1.low - d1.close.shift()).abs()], axis=1).max(axis=1)
        a = tr.rolling(14).mean(); a.index = pd.DatetimeIndex(d1["day"].values)
        s.atr = before(a, s.days)
        s.dclose = pd.Series(d1["close"].to_numpy(float), index=pd.DatetimeIndex(d1["day"].values))

    def px(s, m):
        return s.P["open"][m]

    def ret(s, a, z, prev=False):
        """% return from minute a (of the previous day if prev) to minute z, points over the true price at a."""
        p0, t0 = s.px(a), s.P["true"][a]
        if prev:
            p0, t0 = p0.shift(1), t0.shift(1)
        return 100 * (s.px(z) - p0) / t0


def before(ser, days, stale=6):
    """last value dated strictly BEFORE each day, at most `stale` calendar days old."""
    ser = ser.dropna().sort_index()
    i = np.searchsorted(ser.index.values, days.values, side="left") - 1
    ok = i >= 0
    v = np.where(ok, ser.to_numpy(float)[np.clip(i, 0, None)], np.nan)
    age = (days.values - ser.index.values[np.clip(i, 0, None)]) / np.timedelta64(1, "D")
    return pd.Series(np.where(ok & (age <= stale), v, np.nan), index=days)


def tz(ser, n=252):
    r = ser.rolling(n)
    return (ser - r.mean()) / r.std()


def hac(y, X, lags=5):
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return m, d


def by_period(d, x):
    """slope of y on x inside each period."""
    o = {}
    for n, a, z in PER:
        q = d[(d.index >= a) & (d.index <= z)]
        o[n] = {"n": len(q), "slope": round(float(np.polyfit(q[x], q["y"], 1)[0]), 4) if len(q) > 10 else None}
    return o


# =============================================================================================== questions
def q1(g, gexz, vix):
    c = [m for m in range(570, 960, 5)]
    rng = 100 * (g.P["high"][c].max(axis=1) - g.P["low"][c].min(axis=1)) / g.P["true"][570]
    rng = rng[g.P["open"][955].notna() & g.P["open"][570].notna()]
    y = np.log(rng)
    d = pd.DataFrame({"y": y, "l1": y.shift(1), "l5": y.shift(1).rolling(5).mean(), "l22": y.shift(1).rolling(22).mean(),
                      "v": np.log(before(vix, g.days)).reindex(y.index), "g": before(gexz, g.days).reindex(y.index)}).dropna()
    B, A = ["l1", "l5", "l22", "v"], ["l1", "l5", "l22", "v", "g"]
    Y = d["y"].to_numpy()
    def walk(cols):
        X = np.c_[np.ones(len(d)), d[cols].to_numpy()]
        return np.array([X[i] @ np.linalg.lstsq(X[:i], Y[:i], rcond=None)[0] for i in range(250, len(d))])
    fb, fa, yo = walk(B), walk(A), Y[250:]
    hist = np.array([Y[:i].mean() for i in range(250, len(d))])
    eb, ea = yo - fb, yo - fa
    cw = pd.Series(eb ** 2 - (ea ** 2 - (fb - fa) ** 2), index=d.index[250:])
    m = sm.OLS(cw.to_numpy(), np.ones(len(cw))).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    full, _ = hac(d["y"], d[A])
    true = g.P["true"][570].reindex(d.index[250:]).to_numpy()
    pts = lambda f: np.exp(f) / 100 * true
    act = pts(yo)
    raw = d["y"].corr(d["g"], method="spearman")
    per = {}
    for n, a, z in PER:
        k = np.asarray((cw.index >= a) & (cw.index <= z))
        per[n] = {"n": int(k.sum()), "mse_cut_pct": round(100 * (1 - (ea[k] ** 2).mean() / (eb[k] ** 2).mean()), 2) if k.any() else None}
    terc = pd.qcut(d["g"], 3, labels=["low", "mid", "high"])
    med = {str(k): round(float(np.exp(d["y"][terc == k]).median()), 3) for k in ["low", "mid", "high"]}
    return {"n_oos": len(yo), "p": float(m.pvalues[0]), "cw_t": round(float(m.tvalues[0]), 2),
            "r2_oos_base": round(1 - (eb ** 2).sum() / ((yo - hist) ** 2).sum(), 4), "r2_oos_plus": round(1 - (ea ** 2).sum() / ((yo - hist) ** 2).sum(), 4),
            "mse_cut_pct": round(100 * (1 - (ea ** 2).mean() / (eb ** 2).mean()), 2), "coef_g": round(float(full.params["g"]), 4),
            "t_g": round(float(full.tvalues["g"]), 2), "spearman_raw": round(float(raw), 3), "median_range_pct_by_gamma_third": med,
            "mean_abs_error_pts_base": round(float(np.abs(act - pts(fb)).mean()), 1), "mean_abs_error_pts_plus": round(float(np.abs(act - pts(fa)).mean()), 1),
            "periods": per}


def q2(g, gexz, vix):
    e = list(range(570, 961, 30))
    v0 = before(vix, g.days) / 100 / np.sqrt(252) * 100
    x = pd.DataFrame({h: g.ret(e[h], e[h + 1]) / v0 for h in range(13)}).dropna()
    gz, vz = before(gexz, g.days).reindex(x.index), before(tz(vix), g.days).reindex(x.index)
    L = []
    for h in range(1, 13):
        L.append(pd.DataFrame({"y": x[h], "x": x[h - 1], "g": gz, "v": vz, "h": h, "day": x.index}))
    d = pd.concat(L).dropna().reset_index(drop=True)
    d["xg"], d["xv"] = d.x * d.g, d.x * d.v
    C = ["x", "xg", "xv", "g", "v"]
    m = sm.OLS(d.y, sm.add_constant(d[C])).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.day)[0]})
    slots = []
    for h, q in d.groupby("h"):
        k = sm.OLS(q.y, sm.add_constant(q[C])).fit(cov_type="HC1")
        slots.append({"slot": f"{e[h]//60:02d}:{e[h]%60:02d}", "b": round(float(k.params["x"]), 3), "c": round(float(k.params["xg"]), 3), "p": float(k.pvalues["xg"])})
    p = np.array([s["p"] for s in slots]); o = np.argsort(p); q = np.empty(12)
    q[o] = np.minimum.accumulate((p[o] * 12 / np.arange(1, 13))[::-1])[::-1]
    for s, a in zip(slots, q):
        s["bh"] = round(float(min(a, 1)), 3); s["p"] = round(s["p"], 4)
    per = {}
    dd = pd.to_datetime(d.day)
    for n, a, z in PER:
        r = d[(dd >= a) & (dd <= z)]
        k = sm.OLS(r.y, sm.add_constant(r[C])).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(r.day)[0]})
        per[n] = {"days": int(r.day.nunique()), "c": round(float(k.params["xg"]), 4), "t": round(float(k.tvalues["xg"]), 2)}
    lo, hi = d[d.g <= d.g.quantile(1 / 3)], d[d.g >= d.g.quantile(2 / 3)]
    # descriptive (no test): size of each half hour in VIX units, low vs high gamma third
    ax = x.abs(); a, z = gz.quantile(1 / 3), gz.quantile(2 / 3)
    size = {f"{e[h]//60:02d}:{e[h]%60:02d}": [round(float(ax[h][gz <= a].mean()), 3), round(float(ax[h][gz >= z].mean()), 3)] for h in range(13)}
    return {"n": len(d), "days": int(d.day.nunique()), "b": round(float(m.params["x"]), 4), "c": round(float(m.params["xg"]), 4), "t": round(float(m.tvalues["xg"]), 2),
            "p": float(m.pvalues["xg"]), "mde80_c": round(2.8 * float(m.bse["xg"]), 4), "corr_low_gamma": round(float(lo.x.corr(lo.y)), 3), "corr_high_gamma": round(float(hi.x.corr(hi.y)), 3),
            "slots": slots, "periods": per, "abs_move_low_vs_high_gamma_in_VIX_units": size}


def sess(g):
    return g.ret(1080, 955)


def slope(g, x, unit):
    y = sess(g)
    m, d = hac(y, x.rename("x").to_frame())
    sd = float(d.x.std())
    return {"n": len(d), "slope": round(float(m.params["x"]), 4), "unit": unit, "t": round(float(m.tvalues["x"]), 2), "p": float(m.pvalues["x"]),
            "bp_per_sd": round(100 * float(m.params["x"]) * sd, 1), "mde80_bp_per_sd": round(280 * float(m.bse["x"]) * sd, 1), "periods": by_period(d, "x")}


def close_flow(g):
    lh = g.ret(930, 960).shift(1)
    rod = g.ret(960, 930, prev=True).shift(1)
    return lh, rod


def rebal_signal(spx, days):
    r = spx.dropna().sort_index().pct_change().to_numpy()
    S = np.zeros((26, len(r)))
    for k in range(26):
        dl, w = k / 1000, 0.6
        for i in range(1, len(r)):
            if abs(w - 0.6) >= dl:
                w = 0.6
            w = w * (1 + r[i]) / (w * (1 + r[i]) + 1 - w)
            S[k, i] = w - 0.6
    s = pd.Series(S.mean(axis=0), index=spx.dropna().sort_index().index)
    return before(s / s.expanding(252).std(), days)


def expiry_days(days):
    fr = pd.date_range("2021-10-01", END, freq="WOM-3FRI")
    ex = {pd.Timestamp("2022-04-15"): pd.Timestamp("2022-04-14"), pd.Timestamp("2025-04-18"): pd.Timestamp("2025-04-17"), pd.Timestamp("2026-06-19"): pd.Timestamp("2026-06-18")}
    return pd.DatetimeIndex([ex.get(f, f) for f in fr]).intersection(days)


def q5(g):
    up, dn = g.ret(1080, 570), g.ret(570, 720)
    t = (up - dn).dropna()
    E = expiry_days(g.days)
    fri = t[(t.index.dayofweek == 4) | t.index.isin(E)]
    is_e = fri.index.isin(E)
    act = fri[is_e].mean() - fri[~is_e].mean()
    rng = np.random.default_rng(7); n = 300 if SMOKE else 10000
    nul = np.array([(lambda k: fri[k].mean() - fri[~k].mean())(rng.permutation(is_e)) for _ in range(n)])
    se = np.sqrt(fri[is_e].var() / is_e.sum() + fri[~is_e].var() / (~is_e).sum())
    per = {}
    for nme, a, z in PER:
        q = (t.index >= a) & (t.index <= z) & t.index.isin(E)
        per[nme] = {"n": int(q.sum()), "overnight_bp": round(100 * float(up.reindex(t.index)[q].mean()), 1), "morning_bp": round(100 * float(dn.reindex(t.index)[q].mean()), 1)}
    f = fri.index
    return {"n_expiry": int(is_e.sum()), "n_other": int((~is_e).sum()), "overnight_bp_expiry": round(100 * up[f][is_e].mean(), 1), "overnight_bp_other": round(100 * up[f][~is_e].mean(), 1),
            "morning_bp_expiry": round(100 * dn[f][is_e].mean(), 1), "morning_bp_other": round(100 * dn[f][~is_e].mean(), 1), "tent_diff_bp": round(100 * float(act), 1),
            "p": float((1 + (np.abs(nul) >= abs(act)).sum()) / (n + 1)), "mde80_bp": round(280 * float(se), 1), "periods": per}


def trend_change(g, L=(20, 50, 100, 200)):
    c = g.dclose
    s = sum(np.sign(c - c.rolling(k).mean()) for k in L) / len(L)
    return before(s.diff(), g.days)


# =============================================================================================== rules
def sig(g, side, a=1080, z=955):
    side = side.reindex(g.days).fillna(0)
    t0, t1 = g.P["t"][a], g.P["t"][z]
    m = (side != 0) & t0.notna() & t1.notna() & g.atr.notna()
    return pd.DataFrame({"time": t0[m].astype("int64").to_numpy(), "side": side[m].astype(int).to_numpy(), "stop_pts": g.atr[m].to_numpy(), "exit_time": t1[m].astype("int64").to_numpy()})


def r3(g, th=1.0):
    lh, rod = close_flow(g)
    return sig(g, -np.sign(lh).where((rod.abs() >= th) & (np.sign(lh) == np.sign(rod)), 0))


def r4(g, k=1.0):
    s = g.reb
    return sig(g, pd.Series(np.where(s >= k, -1, np.where(s <= -k, 1, 0)), index=g.days))


def r5(g, z=720):
    e = pd.Series(g.days.isin(expiry_days(g.days)).astype(int), index=g.days)
    return pd.concat([sig(g, e, 1080, 570), sig(g, -e, 570, z)]).sort_values("time").reset_index(drop=True)


def r6(g, L=(20, 50, 100, 200)):
    return sig(g, np.sign(trend_change(g, L)))


RULES = {"R3": (r3, 1.0, [0.5, 1.5]), "R4": (r4, 1.0, [0.5, 1.5]), "R5": (r5, 720, [660, 780]), "R6": (r6, (20, 50, 100, 200), [(10, 30, 60, 120), (25, 60, 120, 240)])}


def st(tr):
    o = {}
    d = pd.to_datetime(tr["day"])
    for n, a, z in PER + [("2026 all", "2026-01-01", END), ("ALL", "2021-10-01", END)]:
        x = tr.loc[(d >= a) & (d <= z), "usd"].to_numpy(float)
        o[n] = {"trades": len(x), "net": round(float(x.sum())), "PF": round(H._pf(x), 2) if len(x) else None, "maxDD": round(H._dd(x))}
    return o


def rule(k, g, e):
    f, main, nb = RULES[k]
    s = f(g, main); tr = H.simulate(s, "NQ"); tr.to_csv(os.path.join(HERE, f"trades_{k}_NQ.csv"), index=False)
    es = H.simulate(f(e, main), "ES"); es.to_csv(os.path.join(HERE, f"trades_{k}_ES.csv"), index=False)
    S = st(tr); N = [st(H.simulate(f(g, v), "NQ"))["2021-25"]["net"] for v in nb]
    n = 20 if SMOKE else 200
    ps, pt = (H.placebo(s, "NQ", n=n, mode=m)["p"] for m in ("direction", "time"))
    dsr = H.deflated_sharpe(H.daily(tr, end=END), 1)["dsr"]
    mo = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum(); net = tr["usd"].sum()
    share = round(float(mo.max() / net), 2) if net > 0 else None
    esn = round(float(es["usd"].sum()))
    c = {"1 periods": all(S[p]["net"] > 0 for p in ("2021-25", "2026H1", "2026Jul1-Oct16", "2026 all")), "2 placebo": ps <= .05 and pt <= .05, "3 dsr": dsr >= .95,
         "4 ES": esn > 0, "5 neighbours": all(x > 0 for x in N), "6 month": share is not None and share <= .40}
    return {"stats": S, "placebo_side": ps, "placebo_time": pt, "dsr_n1": dsr, "ES_net": esn, "ES_trades": len(es), "neighbours_2021_25": N, "best_month_share": share,
            "avg_stop_usd": round(float(tr["risk_pts"].mean() * 2)), "stopped_pct": round(100 * float((tr.reason == "STOP").mean()), 1), "CG1": "PASS" if all(c.values()) else "FAIL", "failed": [a for a, b in c.items() if not b]}


def main():
    g, e = G("NQ"), G("ES")
    gx, vix = H.context_1d("GEX"), H.context_1d("VIX")["close"]
    gexz = tz(gx["gex"])
    for z in (g, e):
        z.reb = rebal_signal(gx["price"], z.days)
    Q = OUT["questions"] = {}
    Q["Q1"] = q1(g, gexz, vix)
    Q["Q2"] = q2(g, gexz, vix)
    lh, _ = close_flow(g)
    Q["Q3"] = slope(g, lh, "% next session per % last half hour")
    Q["Q4"] = slope(g, g.reb, "% next session per expanding sd of the signal")
    Q["Q5"] = q5(g)
    Q["Q6"] = slope(g, trend_change(g), "% next session per 1.0 of score change")
    ks = sorted(Q, key=lambda k: Q[k]["p"]); run = 0
    for i, k in enumerate(ks):
        run = max(run, min(1, Q[k]["p"] * (6 - i))); Q[k]["holm6"] = round(run, 4)
    OUT["rules"] = {k: rule(k, g, e) for k in RULES}
    json.dump(OUT, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    L = ["| rule | trades | net 2021-25 | 2026H1 | Jul-Oct16 | fresh | PF all | max DD | p side / time | DSR1 | ES | neighbours | CG-1 |", "|" + "---|" * 13]
    for k, r in OUT["rules"].items():
        s = r["stats"]
        L.append(f"| {k} | {s['ALL']['trades']} | " + " | ".join(f"{s[n]['net']:+,}" for n, _, _ in PER) + f" | {s['ALL']['PF']} | {s['ALL']['maxDD']:,} | {r['placebo_side']:.3f} / {r['placebo_time']:.3f} | {r['dsr_n1']} | {r['ES_net']:+,} | {r['neighbours_2021_25']} | {r['CG1']} {', '.join(r['failed'])} |")
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(L) + "\n")
    print(json.dumps(Q, indent=1, default=float)); print("\n".join(L)); print(json.dumps({k: {a: b for a, b in v.items() if a != "stats"} for k, v in OUT["rules"].items()}, default=float))


if __name__ == "__main__":
    main()
