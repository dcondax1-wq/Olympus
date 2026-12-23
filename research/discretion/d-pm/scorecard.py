"""d-pm part 2: the portfolio-manager scorecard (PREREG part 2) + the audit's measurable numbers. Research only.

    python -X utf8 research/discretion/d-pm/scorecard.py      -> scorecard.json (+ printed tables)
Flat $250 risk a trade (integer micros, min 1, cap 20), costs in, 2021-10-18 .. 2026-12-17, zeros on no-trade days.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402
import streams as S  # noqa: E402

PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("Jul1-Oct16", "2026-07-01", "2026-10-16"),
       ("FRESH", "2026-10-17", "2026-12-17"), ("2026", "2026-01-01", "2026-12-17"), ("ALL", "2021-10-18", "2026-12-17")]
ALL6 = S.NAMES


def dd_stats(x: pd.Series):
    eq = x.cumsum().to_numpy()
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    dd = peak - eq
    days = pd.to_datetime(x.index)
    longest, start = 0, None
    for i in range(len(eq)):
        if dd[i] > 1e-9:
            if start is None:
                start = days[i - 1] if i > 0 else days[i]
            longest = max(longest, (days[i] - start).days)
        else:
            start = None
    return float(dd.max()), int(longest)


def metrics(x: pd.Series, usd_trades: np.ndarray):
    sd = x.std(ddof=1)
    down = math.sqrt(float((np.minimum(x.to_numpy(), 0) ** 2).mean()))
    mdd, mlen = dd_stats(x)
    m = x.groupby(pd.to_datetime(x.index).to_period("M")).sum()
    net = float(x.sum())
    top5 = float(np.sort(usd_trades)[-5:].sum()) if len(usd_trades) >= 5 else float(usd_trades.sum())
    ann = float(x.mean()) * 252
    return {"net": round(net, 0), "usd_month": round(net / (len(x) / 21.0), 0), "sharpe": round(float(x.mean() / sd * math.sqrt(252)), 2) if sd else None,
            "sortino": round(float(x.mean() / down * math.sqrt(252)), 2) if down else None,
            "mar": round(ann / mdd, 2) if mdd else None, "max_dd": round(mdd, 0), "dd_days": mlen,
            "worst_month": round(float(m.min()), 0), "worst_month_at": str(m.idxmin()), "losing_months": int((m < 0).sum()),
            "months": int(len(m)), "top5_share": round(top5 / net, 2) if net > 0 else None}


def regimes(cal):
    """per trading day: vix band, trend, vol tercile (all from the prior day's close)"""
    vix = H.context_1d("VIX")["close"]
    vix.index = pd.to_datetime(vix.index).normalize()
    dt = H.day_table("NQ")
    dt.index = pd.to_datetime(dt.index)
    c = dt["c"]
    sma50 = c.rolling(50).mean()
    adr = (dt["h"] - dt["l"]).rolling(20).mean() / c
    out = {}
    v_idx = vix.index.to_numpy()
    cut = adr[(adr.index >= "2021-10-18") & (adr.index <= "2025-12-31")].quantile([1 / 3, 2 / 3]).to_numpy()
    for d in cal:
        D = pd.Timestamp(d)
        j = np.searchsorted(v_idx, np.datetime64(D)) - 1
        v = float(vix.iloc[j]) if j >= 0 else np.nan
        k = dt.index.searchsorted(D) - 1
        tr = ("up" if c.iloc[k] > sma50.iloc[k] else "down") if k >= 50 else "na"
        a = adr.iloc[k] if k >= 20 else np.nan
        vb = "na" if not np.isfinite(a) else ("low" if a < cut[0] else ("mid" if a < cut[1] else "high"))
        out[d] = {"vix": "na" if not np.isfinite(v) else ("<15" if v < 15 else ("15-20" if v <= 20 else ">20")), "trend": tr, "vol": vb}
    return out, [float(x) for x in cut]


def main():
    cal = S.calendar()
    names = ALL6 + S.REF
    rows = {n: S.load(n) for n in names}
    daily = pd.DataFrame({n: S.usd_daily(rows[n], cal) for n in names})
    dt = H.day_table("NQ")
    dt.index = pd.to_datetime(dt.index).strftime("%Y-%m-%d")
    nq = (dt["c"] - dt["pc"]).reindex(cal).fillna(0.0)
    out = {"days": len(cal), "span": [cal[0], cal[-1]], "streams": {}}

    # ---- scorecard per stream and period
    for n in names:
        usd = S.trade_usd(rows[n])
        days = np.array([r["day"] for r in rows[n]])
        o = {}
        for pn, a, z in PER:
            m = (days >= a) & (days <= z)
            x = daily[n][(daily.index >= a) & (daily.index <= z)]
            o[pn] = dict(metrics(x, usd[m]), trades=int(m.sum()), per_week=round(m.sum() / (len(x) / 5.0), 2))
            u = usd[m]
            if len(u) > 2 and u.std() > 0:
                o[pn]["t_stat"] = round(float(u.mean() / (u.std(ddof=1) / math.sqrt(len(u)))), 2)
                o[pn]["trades_for_t2"] = int(math.ceil((2 * u.std(ddof=1) / u.mean()) ** 2)) if u.mean() > 0 else None
        out["streams"][n] = o

    # ---- correlations (all days, zeros in) and to NQ's daily RTH change
    cm = daily[ALL6 + S.REF].copy()
    cm["NQ"] = nq.to_numpy()
    out["corr_all"] = cm.corr().round(3).to_dict()
    c26 = cm[cm.index >= "2026-01-01"]
    out["corr_2026"] = c26.corr().round(3).to_dict()
    # traded-days-only pairwise correlation (both traded that day) for the main pairs
    both = {}
    for i, a in enumerate(ALL6):
        for b in ALL6[i + 1:]:
            m = (daily[a] != 0) & (daily[b] != 0)
            both[f"{a}|{b}"] = {"days": int(m.sum()), "corr": round(float(daily[a][m].corr(daily[b][m])), 3) if m.sum() > 10 else None}
    out["corr_both_traded"] = both

    # ---- marginal contribution to the equal-risk book ($250 each, one account's sum)
    book = daily[ALL6].sum(axis=1)
    allm = metrics(book, np.concatenate([S.trade_usd(rows[n]) for n in ALL6]))
    marg = {"ALL6": allm}
    for n in ALL6:
        rest = [k for k in ALL6 if k != n]
        x = daily[rest].sum(axis=1)
        marg[f"without {n}"] = metrics(x, np.concatenate([S.trade_usd(rows[k]) for k in rest]))
    for pair in (["ATLAS", "IBX"], ["ATLAS", "IBX", "A-"]):
        x = daily[pair].sum(axis=1)
        marg["+".join(pair)] = metrics(x, np.concatenate([S.trade_usd(rows[k]) for k in pair]))
    marg["ATLAS alone"] = metrics(daily["ATLAS"], S.trade_usd(rows["ATLAS"]))
    # risk contribution (share of the book's variance) at flat $250
    cov = daily[ALL6].cov()
    w = np.ones(len(ALL6))
    tot = float(w @ cov.to_numpy() @ w)
    marg["risk_share"] = {n: round(float((cov.to_numpy() @ w)[i] / tot), 3) for i, n in enumerate(ALL6)}
    marg["profit_share"] = {n: round(float(daily[n].sum() / book.sum()), 3) for n in ALL6}
    # per-period book vs ATLAS
    pp = {}
    for pn, a, z in PER:
        sl = (daily.index >= a) & (daily.index <= z)
        pp[pn] = {"ATLAS": metrics(daily["ATLAS"][sl], np.array([0.0])), "ALL6": metrics(book[sl], np.array([0.0])),
                  "ATLAS+IBX": metrics(daily[["ATLAS", "IBX"]].sum(axis=1)[sl], np.array([0.0]))}
    marg["by_period"] = pp
    out["marginal"] = marg

    # ---- regime map (labels known before the trade)
    reg, cut = regimes(cal)
    out["vol_cut_2021_25"] = cut
    rm = {}
    for n in names:
        usd = S.trade_usd(rows[n])
        t = pd.DataFrame({"day": [r["day"] for r in rows[n]], "usd": usd})
        for key in ("vix", "trend", "vol"):
            t[key] = [reg[d][key] for d in t.day]
        rm[n] = {}
        for key in ("vix", "trend", "vol"):
            g = {}
            for lab, x in t.groupby(key)["usd"]:
                gw, gl = x[x > 0].sum(), -x[x < 0].sum()
                g[lab] = {"n": int(len(x)), "net": round(float(x.sum()), 0), "pf": round(float(gw / gl), 2) if gl else None,
                          "per_trade": round(float(x.mean()), 0)}
            rm[n][key] = g
        # the same split 2021-25 vs 2026 (does the regime story hold in both halves?)
        rm[n]["split"] = {}
        for half, a, z in (("2021-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-17")):
            th = t[(t.day >= a) & (t.day <= z)]
            rm[n]["split"][half] = {key: {lab: round(float(x.sum()), 0) for lab, x in th.groupby(key)["usd"]} for key in ("vix", "trend", "vol")}
    out["regimes"] = rm
    days_per = {key: pd.Series([reg[d][key] for d in cal]).value_counts().to_dict() for key in ("vix", "trend", "vol")}
    out["regime_days"] = days_per

    # ---- audit numbers that come from the trade lists
    aud = {}
    for n in names:
        R = rows[n]
        q = np.array([S.qty(r["pts"], 250.0) for r in R])
        pts = np.array([r["pts"] for r in R])
        rr = np.array([r["r"] for r in R])
        integer = float((rr * q * pts * 2.0).sum())
        fractional = float((rr * 250.0).sum())
        costs = float((q * (1.90 + 2 * 0.25 * 2.0)).sum())       # commission + the 1-tick-a-side slippage already inside r
        gross_abs = float(np.abs(rr * q * pts * 2.0).sum())
        over = int((pts * 2.0 > 250.0).sum())
        aud[n] = {"net_integer_micros": round(integer, 0), "net_fractional_r_x_250": round(fractional, 0),
                  "costs_usd": round(costs, 0), "costs_share_of_abs_pnl": round(costs / gross_abs, 3),
                  "net_if_costs_x1_5": round(integer - 0.5 * costs, 0), "median_stop_pts": round(float(np.median(pts)), 1),
                  "avg_micros": round(float(q.mean()), 2), "trades_1micro_over_250": over,
                  "avg_risk_usd": round(float((q * pts * 2.0).mean()), 0)}
        # open-loss drawdown vs closed-trade drawdown (MAE where the stream stores it)
        if any(r.get("mae_r") is not None for r in R):
            eq, peak, dd_c, dd_o = 0.0, 0.0, 0.0, 0.0
            for r, qq in zip(R, q):
                u = r["pts"] * 2.0 * qq
                mae = (r["mae_r"] if r.get("mae_r") is not None else min(r["r"], S.MAE_DEFAULT)) * u
                dd_o = max(dd_o, peak - (eq + min(mae, 0.0)))
                eq += r["r"] * u
                peak = max(peak, eq)
                dd_c = max(dd_c, peak - eq)
            aud[n]["max_dd_closed"] = round(dd_c, 0)
            aud[n]["max_dd_with_open_loss"] = round(dd_o, 0)
    out["audit"] = aud
    json.dump(out, open(os.path.join(HERE, "scorecard.json"), "w"), indent=1, default=float)
    daily.assign(NQ=nq.to_numpy()).to_csv(os.path.join(HERE, "daily_250.csv"))

    # ---- print
    print(f"{'stream':6s} | " + " | ".join(f"{p}" for p, *_ in PER))
    for n in names:
        o = out["streams"][n]
        print(f"{n:6s} | " + " | ".join(f"${o[p]['usd_month']:,.0f}/mo S{o[p]['sharpe']}" for p, *_ in PER))
    for n in names:
        a = o = out["streams"][n]["ALL"]
        print(n, {k: a[k] for k in ("sharpe", "sortino", "mar", "max_dd", "dd_days", "worst_month", "top5_share", "losing_months")})
    print("corr", pd.DataFrame(out["corr_all"]).round(2).to_string())
    print("marginal", {k: (v["usd_month"], v["sharpe"], v["max_dd"]) for k, v in marg.items() if isinstance(v, dict) and "sharpe" in v})
    print("risk share", marg["risk_share"], "profit share", marg["profit_share"])
    print("audit", json.dumps(aud, indent=0)[:3000])


if __name__ == "__main__":
    main()
