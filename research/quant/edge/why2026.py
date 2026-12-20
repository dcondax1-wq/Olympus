"""Part 2: why 2026? Monthly bot R against market factors 2021-11..2026-12 (descriptive; correlation is not cause). PREREG.md H1-H6.

    python -X utf8 research/quant/edge/why2026.py     # -> why2026.json (+ printed tables)
Price level uses the UNADJUSTED price (data/NQ_1d.csv is additively back-adjusted: unadjusted = adjusted - the gaps of the rolls
after the bar, data/NQ_rolls.json). Point measures (ranges, stops) are not changed by an additive adjustment.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ENGINE_COST_PTS = 1.2                     # commission $1.40 + 2 ticks per micro round trip, in points ($2/pt)
LANE_COST_PTS = 1.45                      # this lane's standard: $1.90 + 2 ticks
SIGN = {"cost_r": -1, "stop_pct": -1, "price": 0, "rng_pct": 1, "rng_pts": 1, "atr_pts": 1, "vix": 1, "vxn": 1,
        "rev_share": 1, "eff": 1, "ac30": 1, "on_share": 1, "gap_pct": 0}
HYP = {"H1 price level / cost share": ["cost_r", "stop_pct", "price"], "H2 volatility level": ["rng_pct", "rng_pts", "atr_pts", "vix", "vxn"],
       "H3 sweep reverses by the close": ["rev_share"], "H4 trend persistence": ["eff", "ac30"], "H5 overnight gap / share": ["on_share", "gap_pct"]}
PRIMARY = {"H1 price level / cost share": "cost_r", "H2 volatility level": "rng_pct", "H3 sweep reverses by the close": "rev_share",
           "H4 trend persistence": "eff", "H5 overnight gap / share": "on_share"}


def unadjust(t: np.ndarray, px: np.ndarray) -> np.ndarray:
    R = json.load(open(os.path.join(ROOT, "data", "NQ_rolls.json")))["rolls"]
    adj = np.zeros(len(t))
    for r in R:
        adj += np.where(t < r["switch_t"], r["gap"], 0.0)
    return px - adj


def daily_features() -> pd.DataFrame:
    b = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    et = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    b["mod"] = et.dt.hour * 60 + et.dt.minute
    # session date: bars from 18:00 belong to the next day
    b["sess"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    b["rth"] = (b["mod"] >= 570) & (b["mod"] < 960)
    b["on"] = (b["mod"] >= 1080) | (b["mod"] < 570)
    rows = []
    prev = None
    for d, g in b.groupby("sess", sort=True):
        r = g[g["rth"]]
        o = g[g["on"]]
        if len(r) < 60 or len(o) < 30:
            continue
        H, L, O, C = r["high"].max(), r["low"].min(), r["open"].iloc[0], r["close"].iloc[-1]
        onh, onl = o["high"].max(), o["low"].min()
        steps = np.abs(np.diff(r["close"].values)).sum()
        c30 = r["close"].values[::6]
        x = {"day": d, "t": int(r["time"].iloc[-1]), "O": O, "H": H, "L": L, "C": C, "onh": onh, "onl": onl,
             "eff": abs(C - O) / steps if steps > 0 else np.nan, "rng_pts": H - L,
             "on_share": (onh - onl) / (max(H, onh) - min(L, onl)), "r30": np.diff(np.log(c30)).tolist()}
        if prev is not None:
            x["gap_pts"] = O - prev["C"]
            ev = 0
            rev = 0
            for lvl, up in ((prev["H"], True), (prev["L"], False), (onh, True), (onl, False)):
                hit = H > lvl if up else L < lvl
                if hit:
                    ev += 1
                    rev += (C < lvl) if up else (C > lvl)
            x["sweeps"], x["revs"] = ev, rev
            x["pdc"] = prev["C"]
        rows.append(x)
        prev = x
    D = pd.DataFrame(rows)
    D["price"] = unadjust(D["t"].values, D["C"].values)
    D["rng_pct"] = 100 * D["rng_pts"] / D["price"]
    D["gap_pct"] = 100 * (D["gap_pts"].abs()) / D["price"]
    tr = np.maximum(D["H"], D["pdc"]) - np.minimum(D["L"], D["pdc"])
    D["atr_pts"] = tr.rolling(14, min_periods=5).mean().shift(1)
    for sym in ("VIX", "VXN"):
        v = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_1d.csv"))[["date", "close"]].rename(columns={"date": "day", "close": sym.lower()})
        v[sym.lower()] = v[sym.lower()].shift(0)
        D = D.merge(v, on="day", how="left")
        D[sym.lower()] = D[sym.lower()].ffill().shift(1)          # D-1 close
    D["month"] = D["day"].str[:7]
    return D


def monthly(D: pd.DataFrame, T: pd.DataFrame) -> pd.DataFrame:
    g = D.groupby("month")
    M = pd.DataFrame({"price": g["price"].mean(), "rng_pct": g["rng_pct"].mean(), "rng_pts": g["rng_pts"].mean(),
                      "atr_pts": g["atr_pts"].mean(), "vix": g["vix"].mean(), "vxn": g["vxn"].mean(), "eff": g["eff"].mean(),
                      "on_share": g["on_share"].mean(), "gap_pct": g["gap_pct"].mean(),
                      "rev_share": g["revs"].sum() / g["sweeps"].sum().replace(0, np.nan)})
    ac = {}
    for m, gg in g:
        r = np.concatenate([np.asarray(x) for x in gg["r30"]])
        ac[m] = float(np.corrcoef(r[:-1], r[1:])[0, 1]) if len(r) > 20 else np.nan
    M["ac30"] = pd.Series(ac)
    T = T.copy()
    T["month"] = T["day"].str[:7]
    T["cost_r"] = ENGINE_COST_PTS / T["risk_pts"]
    T["gross_r"] = T["r"] + T["cost_r"]
    T = T.merge(D[["day", "price"]], on="day", how="left")
    T["stop_pct"] = 100 * T["risk_pts"] / T["price"]
    for bot in ("LIT", "ATLAS"):
        tb = T[T["bot"] == bot].groupby("month")
        M[f"{bot}_n"] = tb.size()
        M[f"{bot}_r"] = tb["r"].mean()
        M[f"{bot}_gross_r"] = tb["gross_r"].mean()
        M[f"{bot}_cost_r"] = tb["cost_r"].mean()
        M[f"{bot}_stop_pct"] = tb["stop_pct"].mean()
        M[f"{bot}_stop_pts"] = tb["risk_pts"].mean()
    return M[M.index >= "2021-11"], T


def spearman(x, y):
    rx, ry = pd.Series(x).rank().values, pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0, 1])


def perm_p(x, y, sign, n=2000, seed=11):
    rng = np.random.default_rng(seed)
    r0 = spearman(x, y)
    null = np.array([spearman(x, rng.permutation(y)) for _ in range(n)])
    if sign == 0:
        return r0, float((np.abs(null) >= abs(r0)).mean())
    return r0, float(((null * sign) >= r0 * sign).mean())


def holm(ps):
    k = sorted(range(len(ps)), key=lambda i: ps[i])
    out, m, run = [None] * len(ps), len(ps), 0.0
    for j, i in enumerate(k):
        run = max(run, min(1.0, (m - j) * ps[i]))
        out[i] = run
    return out


def analyse(M: pd.DataFrame) -> dict:
    res = {}
    is25 = M.index <= "2025-12"
    is26 = M.index >= "2026-01"
    for bot in ("LIT", "ATLAS"):
        ok = M[f"{bot}_n"].fillna(0) >= 3
        y = M[f"{bot}_r"]
        for h, facs in HYP.items():
            for f in facs:
                col = f"{bot}_{f}" if f in ("cost_r", "stop_pct") else f
                x = M[col]
                m = ok & x.notna() & y.notna()
                s = SIGN[f]
                r_all, p_all = perm_p(x[m].values, y[m].values, s)
                m25 = m & is25
                r25 = spearman(x[m25].values, y[m25].values)
                lo, hi = np.percentile(x[m25], [10, 90])
                f26 = float(x[m & is26].mean())
                res[f"{bot}|{f}"] = {"bot": bot, "hyp": h, "factor": f, "primary": PRIMARY[h] == f, "pred_sign": s,
                                     "rho_all": round(r_all, 3), "p_all": round(p_all, 4), "rho_2021_25": round(r25, 3),
                                     "months": int(m.sum()), "f_2021_25_p10_p90": [round(lo, 4), round(hi, 4)],
                                     "f_2021_25_mean": round(float(x[m25].mean()), 4), "f_2026_mean": round(f26, 4),
                                     "f_2026_outside_mid80": bool(f26 < lo or f26 > hi)}
    prim = [k for k, v in res.items() if v["primary"]]
    adj = holm([res[k]["p_all"] for k in prim])
    for k, a in zip(prim, adj):
        v = res[k]
        v["p_holm"] = round(a, 4)
        same = (np.sign(v["rho_2021_25"]) == np.sign(v["rho_all"])) and (v["pred_sign"] == 0 or np.sign(v["rho_all"]) == v["pred_sign"])
        v["lines_up"] = bool(a < 0.05 and same and v["f_2026_outside_mid80"])
    return res


def years(T: pd.DataFrame, D: pd.DataFrame) -> dict:
    out = {}
    T = T.assign(year=T["day"].str[:4])
    D = D.assign(year=D["day"].str[:4])
    for y, g in D.groupby("year"):
        row = {"price": round(float(g["price"].mean())), "rng_pts": round(float(g["rng_pts"].mean()), 1),
               "rng_pct": round(float(g["rng_pct"].mean()), 3), "vix": round(float(g["vix"].mean()), 1),
               "vxn": round(float(g["vxn"].mean()), 1), "rev_share": round(float(g["revs"].sum() / g["sweeps"].sum()), 3),
               "eff": round(float(g["eff"].mean()), 3), "on_share": round(float(g["on_share"].mean()), 3)}
        for bot in ("LIT", "ATLAS"):
            t = T[(T["bot"] == bot) & (T["year"] == y)]
            if len(t):
                row[bot] = {"n": int(len(t)), "avg_r": round(float(t["r"].mean()), 3), "gross_r": round(float(t["gross_r"].mean()), 3),
                            "cost_r": round(float(t["cost_r"].mean()), 3), "stop_pts": round(float(t["risk_pts"].median()), 1),
                            "stop_pct": round(float(t["stop_pct"].median()), 3), "win": round(100 * float((t["r"] > 0).mean()), 1),
                            "big_win_share": round(100 * float((t["r"] > 3).mean()), 1)}
        out[y] = row
    return out


def h6(T: pd.DataFrame) -> dict:
    p = os.path.join(HERE, "h6_tf.json")
    if not os.path.exists(p):
        return {}
    X = json.load(open(p))
    win = {"2021-11..2025-12": ("2021-10-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"),
           "2026 Jul 1-Oct 16": ("2026-07-01", "2026-10-16"), "FRESH Oct 17-Dec 17": ("2026-10-17", "2026-12-17")}

    def s(rows, a, b, usd=False):
        r = [x for x in rows if a <= x["day"] <= b]
        v = np.array([x["r"] for x in r])
        if not len(v):
            return {"n": 0}
        o = {"n": len(v), "avg_r": round(float(v.mean()), 3), "sum_r": round(float(v.sum()), 1),
             "pf_r": round(float(v[v > 0].sum() / -v[v < 0].sum()), 2) if (v < 0).any() else None}
        if usd:
            u = np.array([x["usd"] for x in r])
            o["net_usd"] = round(float(u.sum()))
        return o
    lit1 = [{"day": d, "r": r, "usd": u} for d, r, u in T[T["bot"] == "LIT"][["day", "r", "usd"]].values]
    out = {"LIT 1m (live)": {w: s(lit1, a, b, True) for w, (a, b) in win.items()},
           "LIT 5m only": {w: s(X.get("lit_5m", []), a, b, True) for w, (a, b) in win.items()}}
    for k in ("atlas_1m", "atlas_5m"):
        if X.get(k):
            out[f"ATLAS members raw, {k[-2:]}"] = {w: s(X[k], a, b) for w, (a, b) in win.items() if a >= "2026"}
    return out


def main():
    T = pd.read_csv(os.path.join(HERE, "trades_all.csv.gz"))
    D = daily_features()
    M, T2 = monthly(D, T)
    res = analyse(M)
    Y = years(T2, D)
    out = {"what": "monthly bot R vs market factors, Spearman + permutation p (2,000), Holm over the 10 primary tests; correlation is not cause",
           "tests": res, "years": Y, "h6": h6(T),
           "monthly": json.loads(M.round(4).to_json(orient="index"))}
    with open(os.path.join(HERE, "why2026.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(f"{'bot|factor':22s} {'rho':>6s} {'p':>6s} {'holm':>6s} {'rho25':>6s} {'25 mean':>9s} {'26 mean':>9s} out lines")
    for k, v in res.items():
        print(f"{k:22s} {v['rho_all']:6.2f} {v['p_all']:6.3f} {str(v.get('p_holm',''))[:6]:>6s} {v['rho_2021_25']:6.2f} "
              f"{v['f_2021_25_mean']:9.4f} {v['f_2026_mean']:9.4f} {int(v['f_2026_outside_mid80'])} {v.get('lines_up','')}")
    for y, r in Y.items():
        print(y, r)
    for k, v in out["h6"].items():
        print(k, v)


if __name__ == "__main__":
    main()
