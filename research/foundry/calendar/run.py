"""Foundry lane CALENDAR (day-1221-f-calendar): the 5 pre-registered tests of PREREG.md (commit 26323dfc), NQ + ES.
Paper research only. -> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/calendar/run.py            # everything (~10-20 min, placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/calendar/run.py --quick    # no placebos (smoke)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402
from tools.quant import true_levels as TL  # noqa: E402

N_VARIANTS = 20
FAMILY = "calendar"
DATA = os.path.join(ROOT, "data")
QUICK = "--quick" in sys.argv


# ------------------------------------------------------------------------------------------------ shared day frames
def frame(sym):
    """One row per trading day: 18:00 open bar t, 09:30 bar t, 16:00 bar t, RTH o/c, ATR14 known at the prior close."""
    b = H.load_bars(sym, "5m")
    g = H.day_table(sym)
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    eth = b[b["mod"] >= 18 * 60]
    g["t18"] = eth.groupby("day")["t"].min()
    g["t930"] = b[b["mod"] == 570].groupby("day")["t"].min()
    g["t1600"] = b[b["mod"] == 960].groupby("day")["t"].min()
    g["t1600"] = g["t1600"].fillna(b.groupby("day")["t"].max())   # early-close days: out at the open of the day's last bar
    g["prev_rth_ret"] = (g["c"] - g["o"]).shift(1)
    g.index = pd.DatetimeIndex(g.index)
    return g


def ctx_close(name, col="close"):
    df = pd.read_csv(os.path.join(DATA, f"{name}_1d.csv"))
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()[col]


def prev_value(series, days):
    """Value at the last date strictly before each trading day (known at the prior close)."""
    s = series.dropna()
    idx = np.searchsorted(s.index.values, days.values, side="left") - 1
    out = np.where(idx >= 0, s.values[np.clip(idx, 0, None)], np.nan)
    return pd.Series(out, index=days)


def rv22(sym):
    """Per trading day: 10,000 x sum of squared 5m returns (point change / true price, inside one contract segment)."""
    b = H.load_bars(sym, "5m")
    c = b["close"].to_numpy(float)
    t = b["t"].to_numpy(np.int64)
    off = TL.offsets(t, "true") if sym == "NQ" else 0.0
    tc = c - off
    r = np.r_[np.nan, np.diff(c) / tc[:-1]]
    seg = b["seg"].to_numpy()
    r[np.r_[True, seg[1:] != seg[:-1]]] = np.nan
    d = pd.Series(r ** 2, index=pd.DatetimeIndex(b["day"].values)).groupby(level=0).sum() * 10000.0
    return d.rolling(22).sum()


def full_session(g, mask, stop_atr):
    rows = []
    for day in g.index[mask.fillna(False).to_numpy(bool)]:
        x = g.loc[day]
        if not (np.isfinite(x["atr"]) and np.isfinite(x["t18"])):
            continue
        rows.append({"time": int(x["t18"]), "side": 1, "stop_pts": stop_atr * x["atr"], "exit_time": int(x["t1600"])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ the five rules
def c1(g, sym, stop=1.0):
    cal = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    cal = cal[cal["use"].astype(bool) & cal["kind"].isin(["cpi", "ppi", "nfp", "fomc"])]
    days = set(pd.to_datetime(cal["date"]))
    return full_session(g, pd.Series(g.index.isin(days), index=g.index), stop)


def c2(g, sym, thr=1.00):
    ratio = prev_value(ctx_close("VIX") / pd.read_csv(os.path.join(DATA, "CBOE_vol_1d.csv"), parse_dates=["date"]).set_index("date")["vix3m"],
                       g.index)
    return full_session(g, ratio >= thr, 1.0)


def vrp_rank(g, sym):
    iv = ctx_close("VXN" if sym == "NQ" else "VIX")
    rv = rv22(sym)
    vrp = (iv.reindex(rv.index).ffill() ** 2) / 12.0 - rv
    rank = vrp.rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    return rank.shift(1).reindex(g.index)                  # value at D-1 close used on day D


def c3(g, sym, q=2 / 3):
    return full_session(g, vrp_rank(g, sym) >= q, 1.0)


def c4(g, sym, thr=0.0):
    m = (g["prev_rth_ret"] < thr * g["atr"]) & g["t930"].notna() & g["t18"].notna() & g["atr"].notna()
    rows = [{"time": int(x["t18"]), "side": 1, "stop_pts": 0.5 * x["atr"], "exit_time": int(x["t930"])} for _, x in g[m].iterrows()]
    return pd.DataFrame(rows)


def c5(g, sym, stop=1.0):
    return full_session(g, pd.Series(g.index.month.isin([11, 12, 1, 2, 3, 4]), index=g.index), stop)


RULES = [
    ("C1", "Macro announcement-day premium", "Savor & Wilson 2013 JFQA; Ai & Bansal 2018", c1, {"stop": 1.0}, [{"stop": 0.75}, {"stop": 1.25}]),
    ("C2", "VIX term-structure backwardation long", "Fassas & Hourvouliades 2019 JRFM; Johnson 2017 JFQA", c2, {"thr": 1.00}, [{"thr": 0.95}, {"thr": 1.05}]),
    ("C3", "Variance risk premium long", "Bollerslev, Tauchen & Zhou 2009 RFS", c3, {"q": 2 / 3}, [{"q": 0.60}, {"q": 0.75}]),
    ("C4", "Night after a down day", "Kelly & Clark 2011; Branch & Ma 2012", c4, {"thr": 0.0}, [{"thr": -0.1}, {"thr": 0.1}]),
    ("C5", "Halloween indicator (Nov-Apr long)", "Bouman & Jacobsen 2002 AER", c5, {"stop": 1.0}, [{"stop": 0.75}, {"stop": 1.25}]),
]


# ------------------------------------------------------------------------------------------------ measures
def period_rows(st):
    out = []
    for name, *_ in H.PERIODS:
        if name not in st.index:
            continue
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]), "pf": None if pd.isna(x["PF"]) else float(x["PF"]),
                    "net": float(x["net$"]), "usd_month": float(x["$/mo"]), "max_dd": float(x["maxDD$"]),
                    "win_pct": None if pd.isna(x["win%"]) else float(x["win%"])})
    return out


def month_share(tr):
    if len(tr) == 0:
        return None
    tot = tr["usd"].sum()
    if tot <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tot), 3)


def evals(tr):
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        e50 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=250)
        e25 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=250)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"), "days25k": e25.get("med_days")}
    return out


def neighbour_row(fn, g, sym, kw):
    tr = H.simulate(fn(g, sym, **kw), sym)
    st = H.stats(tr, sym=sym)
    return {"params": kw, "variants": 1, "periods": period_rows(st)}


def main():
    G = {s: frame(s) for s in ("NQ", "ES")}
    results, md = [], []
    for rid, name, src, fn, kw, nbs in RULES:
        g = G["NQ"]
        sig = fn(g, "NQ", **kw)
        tr = H.simulate(sig, "NQ")
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        st = H.stats(tr, sym="NQ")
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr), N_VARIANTS).get("dsr")
        neigh = [neighbour_row(fn, g, "NQ", k) for k in nbs]
        ge = G["ES"]
        sig_es = fn(ge, "ES", **kw)
        tr_es = H.simulate(sig_es, "ES")
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        st_es = H.stats(tr_es, sym="ES")
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(st)
        # ---- gauntlet
        why = []
        if not st.attrs.get("survivor_periods"):
            bad = [p["name"] for p in prs if not (p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF)]
            missing = [n for n, *_ in H.PERIODS if n not in [p["name"] for p in prs] or next(p for p in prs if p["name"] == n)["trades"] == 0]
            why.append("net<=0 or PF<1.15 in " + ", ".join(sorted(set(bad + missing))))
        if not QUICK and not (pdir["p"] < 0.05 and ptim["p"] < 0.05):
            why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
        if dsr is None or not dsr >= 0.95:
            why.append(f"DSR {dsr}")
        es_p1 = next((p for p in period_rows(st_es) if p["name"].startswith("2021")), None)
        if not (es_p1 and es_p1["net"] > 0):
            why.append(f"ES 2025 Apr-Dec net {es_p1['net'] if es_p1 else 'n/a'}")
        for n_ in neigh:
            p1 = n_["periods"][0]
            if not p1["net"] > 0:
                why.append(f"neighbour {n_['params']} 2021-25 net {p1['net']:+.0f}")
        if ms is None or ms > 0.40:
            why.append(f"top month share {ms}")
        tw = [p["per_week"] for p in prs]
        freq_ok = all(2 <= x <= 4 for x in tw)
        if not freq_ok:
            why.append("trades/wk " + "/".join(f"{x:.1f}" for x in tw) + " (filter / add-on, not standalone)")
        r = {"id": rid, "name": name, "source": src, "family": FAMILY, "data": "NQ 5m 2021-10..2026-12 (ES 5m from 2025-04-14)",
             "params": kw, "neighbours": neigh, "variants": 3 + 1, "periods": prs,
             "es": {"periods": period_rows(st_es), "trades": int(len(tr_es))},
             "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "all": {k: (None if pd.isna(v) else float(v)) for k, v in st.loc["ALL"].items()} if "ALL" in st.index else {},
             "verdict": "SURVIVOR" if not why else "FAIL", "why": "; ".join(why) or "passes every gauntlet check"}
        results.append(r)
        print(rid, r["verdict"], r["why"])
        print(H.report(tr, title=f"{rid} NQ", sym="NQ"))
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    # ---- markdown table
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ P1 / P2 / P3 / fresh (1 MNQ) | tr/wk | $/mo ALL | maxDD ALL | p side / time | DSR | ES 2025 net (PF) | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P = r["periods"]
        es1 = r["es"]["periods"][0] if r["es"]["periods"] else {}
        e = r["eval"]
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(f"{p['pf']}" for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P) + f" | {r['all'].get('$/mo', 0):+,.0f} | {r['all'].get('maxDD$', 0):,.0f} | "
                  f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {es1.get('net', 0):+,.0f} ({es1.get('pf')}) | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')}% / {e.get('days50k')} | {e.get('p25k')}% / {e.get('days25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | "
                  f"{r['verdict']} |")
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
