"""WAVE 1211 atlas-ema: causes, base rates, span stats, the 10 pre-registered skip rules, placebo, eval speed.
Reads ledger.csv.gz (ledger.py). Writes results.json, LOSERS20.md, summary tables to stdout.
    python -X utf8 research/wave1211/atlas-ema/analyze.py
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
sys.path.insert(0, ROOT)
from engine.analytics import PLANS, simulate_eval  # noqa: E402

SPANS = {"12mo": ("2025-12-01", "2026-12-31"), "H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"),
         "2021-25": ("2021-11-01", "2025-12-31")}
P25 = {"start": 25000, "target": 1500, "mll": 1000, "lock_above": 100, "min_days_eval": 1, "eval_consistency": None}
P50 = PLANS["builder_50k"]
CAUSES = ("news", "into_level", "vs_daily", "vs_1h", "chase", "noise_stop", "chop", "low_vol", "gave_back")
RULES = {
    "K1 into_level": lambda L: L["room_to_next_level_R"] < 1.0,
    "K2 vs_daily": lambda L: L["htf_trend_1d"] == -L["side"],
    "K3 vs_1h": lambda L: L["htf_trend_1h"] == -L["side"],
    "K4 chase": lambda L: L["chase_atr"] > 1.0,
    "K5 noise_stop": lambda L: L["stop_vs_atr"] < 1.5,
    "K6 macd15 against": lambda L: np.sign(L["macd_hist_15m"]) == -L["side"],
    "K7 rsi1h exhausted": lambda L: ((L["side"] > 0) & (L["rsi14_1h"] > 70)) | ((L["side"] < 0) & (L["rsi14_1h"] < 30)),
    "K8 1h stack not with": lambda L: L["ema_stack_1h"] != L["side"],
    "K9 vwap against": lambda L: L["dist_vwap_R"] * 1.0 > 0,     # VWAP ahead of entry in the trade's direction = price on the wrong side
    "K10 quiet london": lambda L: L["ovn_vs_datr"] < 0.35,
}


def sessions():
    """Trading sessions (weekdays with bars) from the 5m file + the appended pack days."""
    df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])
    t = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    sd = (t.dt.tz_localize(None).dt.normalize() + pd.to_timedelta((t.dt.hour >= 18).astype(int), unit="D")).dt.strftime("%Y-%m-%d")
    S = sorted(set(sd) | {"2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09"})
    return [s for s in S if pd.Timestamp(s).weekday() < 5]


SESS = sessions()


def span(L, k):
    a, b = SPANS[k]
    return L[(L["day"] >= a) & (L["day"] <= b)]


def nsess(k):
    a, b = SPANS[k]
    return sum(1 for s in SESS if a <= s <= b)


def stats(T, k, col="usd_bt"):
    p = T[col].values
    ns = nsess(k)
    gl = -p[p < 0].sum()
    eq = np.cumsum(p)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(p) else 0.0
    return {"n": int(len(p)), "tpw": round(len(p) / (ns / 5), 2), "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (ns / 21)), "dd": round(dd)}


def evals(T, k, cost="bt"):
    a, b = SPANS[k]
    S = [s for s in SESS if a <= s <= b]
    out = {}
    for nm, plan, uc, lc in (("25K", P25, f"usd25_{cost}", f"low25_{cost}"), ("50K", P50, f"usd_{cost}", f"low_{cost}")):
        g = T.groupby("day").agg(p=(uc, "sum"), lo=(lc, "sum"))
        pn = [float(g["p"].get(s, 0.0)) for s in S]
        lo = [float(g["lo"].get(s, 0.0)) for s in S]
        res = [simulate_eval(pn[i:i + 30], plan, lo[i:i + 30]) for i in range(len(S) - 9)]
        nres = len(res) or 1
        ps = [r["days"] for r in res if r["result"] == "PASS"]
        out[nm] = {"pass10": round(100 * sum(1 for r in res if r["result"] == "PASS" and r["days"] <= 10) / nres, 1),
                   "fail10": round(100 * sum(1 for r in res if r["result"] == "FAIL" and r["days"] <= 10) / nres, 1),
                   "pass30": round(100 * len(ps) / nres, 1),
                   "fail30": round(100 * sum(1 for r in res if r["result"] == "FAIL") / nres, 1),
                   "med_days": float(np.median(ps)) if ps else None}
    return out


def fisher_p(a, b, c, d):
    """One-sided Fisher exact p that the flag is MORE common among losers (a of a+b losers vs c of c+d winners)."""
    from math import comb
    n1, n2, k = a + b, c + d, a + c
    tot = comb(n1 + n2, k)
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / tot


def cause_table(T, cost="bt"):
    lose = T[T[f"usd_{cost}"] < 0]
    win = T[T[f"usd_{cost}"] > 0]
    rows = {}
    for c in CAUSES:
        fl, fw = lose[f"f_{c}"].astype(bool), win[f"f_{c}"].astype(bool)
        rows[c] = {"primary": int((lose["cause"] == c).sum()), "primary_usd": round(float(lose.loc[lose["cause"] == c, f"usd_{cost}"].sum())),
                   "in_losers_pct": round(100 * fl.mean(), 1), "in_winners_pct": round(100 * fw.mean(), 1),
                   "ratio": round(fl.mean() / fw.mean(), 2) if fw.mean() else None,
                   "fisher_p": round(fisher_p(int(fl.sum()), int((~fl).sum()), int(fw.sum()), int((~fw).sum())), 4),
                   "flag_net_usd": round(float(T.loc[T[f"f_{c}"].astype(bool), f"usd_{cost}"].sum())),
                   "flag_n": int(T[f"f_{c}"].astype(bool).sum())}
    rows["clean"] = {"primary": int((lose["cause"] == "clean").sum()),
                     "primary_usd": round(float(lose.loc[lose["cause"] == "clean", f"usd_{cost}"].sum()))}
    return {"n_losers": int(len(lose)), "n_winners": int(len(win)), "loss_usd": round(float(lose[f"usd_{cost}"].sum())), "causes": rows,
            "never_worked_pct": round(100 * float(lose["never_worked"].mean()), 1), "fast_pct": round(100 * float(lose["fast"].mean()), 1),
            "never_worked_winners_pct": round(100 * float(win["never_worked"].mean()), 1)}


def placebo(L, mask, rng, n=5000):
    """One-sided p: random removal of the same number of trades per span (H2 + 2021-25) gains >= the rule's gain."""
    gain, sims = 0.0, np.zeros(n)
    for k in ("H2", "2021-25"):
        a, b = SPANS[k]
        sel = (L["day"] >= a) & (L["day"] <= b)
        p = L.loc[sel, "usd_bt"].values
        m = mask[sel].values
        gain += -p[m].sum()
        km = int(m.sum())
        if km:
            idx = np.array([rng.choice(len(p), km, replace=False) for _ in range(n)])
            sims += -p[idx].sum(axis=1)
    return round(float(gain)), round(float((sims >= gain).mean()), 4)


def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = round(run, 4)
    return adj


def bars_story(L, path):
    """The 20 biggest $ losers, read bar by bar (5m, in R from entry, no raw prices)."""
    sys.path.insert(0, HERE)
    import ledger as LG
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    df, _ = LG.frame()
    RS.load_frame(df)
    d = SE.load()
    tix = {int(t): k for k, t in enumerate(d["t"])}
    W12 = L[L["day"] >= "2025-12-01"].sort_values("usd_bt").head(20)
    W = pd.concat([W12, L[L["day"] < "2025-12-01"].sort_values("usd_bt").head(10)])
    out = ["# The 20 biggest ATLAS EMA losers of the last 12 months (Dec 2025 - Dec 9 2026) + the 10 biggest of 2021-25, "
           "bar by bar (COST_BT $, $500 risk)", "",
           "Each bar: ET open time, then open / high / low / close in R from the entry, in the trade's direction "
           "(+ = in favour; the stop is -1.0R). Context bars = the 12 bars before the signal bar. Prices are not shown "
           "(public repo); entry / stop are in the ledger.", ""]
    for _, x in W.iterrows():
        if x["id"] == W.iloc[min(20, len(W12))]["id"] and len(W) > len(W12):
            out.append("# 2021-25: the 10 biggest losers")
            out.append("")
        ei = tix[int(x["entry_ts"])]
        dr, e, risk = int(x["side"]), float(x["entry"]), float(x["risk_pts"])
        xi = ei + int(x["bars_held"]) - 1
        f = lambda v: (v - e) * dr / risk
        out.append(f"## {x['entry_t']} {'long' if dr > 0 else 'short'}  {x['usd_bt']:+,.0f} $  (risk {risk:.1f} pts, {int(x['q'])} micros, "
                   f"exit {x['exit_kind']}, MFE {x['mfe_R']:.2f}R, held {int(x['bars_held'])} bars)")
        out.append(f"Cause: **{x['cause']}** (all: {x['causes_all']}). VIX {x['vix']:.1f}, ADX5 {x['adx14_5m']:.0f}, stop/ATR {x['stop_vs_atr']:.2f}, "
                   f"chase {x['chase_atr']:.2f} ATR, room {x['room_to_next_level_R']:.2f}R, 1h trend {x['htf_trend_1h']:+d}, "
                   f"1d trend {x['htf_trend_1d']:+d}, MACD15 {x['macd_hist_15m']:+.2f}, RSI1h {x['rsi14_1h']:.0f}, news {bool(x['news_tier1_within_30m'])}")
        out.append("")
        out.append("| bar | o | h | l | c | note |")
        out.append("|---|---|---|---|---|---|")
        for j in range(max(0, ei - 13), min(d["n"], xi + 2)):
            hi, lo = (d["h"][j], d["l"][j]) if dr > 0 else (d["l"][j], d["h"][j])
            note = "signal (CISD)" if j == ei - 1 else ("ENTRY" if j == ei else ("EXIT" if j == xi else ""))
            tm = pd.Timestamp(int(d["t"][j]), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%H:%M")
            out.append(f"| {tm} | {f(d['o'][j]):+.2f} | {f(hi):+.2f} | {f(lo):+.2f} | {f(d['c'][j]):+.2f} | {note} |")
        out.append("")
    open(path, "w", encoding="utf-8").write("\n".join(out))


def main():
    L = pd.read_csv(os.path.join(HERE, "ledger.csv.gz"), dtype={"day": str})
    rng = np.random.default_rng(1211)
    res = {"live": {}, "causes": {}, "rules": {}}
    for k in SPANS:
        T = span(L, k)
        res["live"][k] = {"bt": stats(T, k, "usd_bt"), "meas": stats(T, k, "usd_meas"), "eval_bt": evals(T, k, "bt"),
                          "eval_meas": evals(T, k, "meas")}
        res["causes"][k] = {"bt": cause_table(T, "bt"), "meas": cause_table(T, "meas")}
    # rules
    ps = []
    for nm, fn in RULES.items():
        m = fn(L).fillna(False).astype(bool)
        r = {"removed": {}, "spans": {}}
        for k in SPANS:
            sel = (L["day"] >= SPANS[k][0]) & (L["day"] <= SPANS[k][1])
            T = L[sel & ~m]
            r["removed"][k] = int((sel & m).sum())
            r["spans"][k] = {"bt": stats(T, k, "usd_bt"), "meas": stats(T, k, "usd_meas")}
            if k in ("H1", "H2"):
                r["spans"][k]["eval_bt"] = evals(T, k, "bt")
        h1, h1l = r["spans"]["H1"]["bt"], res["live"]["H1"]["bt"]
        r["eligible"] = bool(h1["net"] > h1l["net"] and (h1["pf"] or 0) > (h1l["pf"] or 0) and h1["n"] >= 0.6 * h1l["n"])
        r["gain_oos"], r["p"] = placebo(L, m, rng)
        ps.append(r["p"])
        res["rules"][nm] = r
    for nm, a in zip(RULES, holm(ps)):
        res["rules"][nm]["p_holm"] = a
    el = [nm for nm, r in res["rules"].items() if r["eligible"]]
    pick = max(el, key=lambda nm: res["rules"][nm]["spans"]["H1"]["bt"]["net"]) if el else None
    res["pick"] = pick
    if pick:
        r = res["rules"][pick]
        ok = all(r["spans"][k][c]["net"] >= res["live"][k][c]["net"] for k in ("H2", "2021-25") for c in ("bt", "meas"))
        ok &= r["p_holm"] <= 0.05
        ok &= all(r["spans"]["H2"]["eval_bt"][e]["pass30"] >= res["live"]["H2"]["eval_bt"][e]["pass30"] for e in ("25K", "50K"))
        res["pick_pass"] = bool(ok)
    else:
        res["pick_pass"] = False
    # descriptive: R distribution and the money split
    for k in SPANS:
        T = span(L, k)
        res["live"][k]["by_exit"] = {x: {"n": int((T["exit_kind"] == x).sum()), "usd": round(float(T.loc[T["exit_kind"] == x, "usd_bt"].sum()))}
                                     for x in ("stop", "be", "target", "time")}
        res["live"][k]["cost_paid_bt"] = round(float((T["usd_meas"] - T["usd_bt"]).sum()))
        res["live"][k]["by_side"] = {str(s): stats(T[T["side"] == s], k) for s in (1, -1)}
        res["live"][k]["by_hour"] = {str(hh): {"n": int((T["hour"] == hh).sum()), "usd": round(float(T.loc[T["hour"] == hh, "usd_bt"].sum()))}
                                     for hh in sorted(T["hour"].unique())}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    bars_story(L, os.path.join(HERE, "LOSERS20.md"))
    print(json.dumps({"live": {k: res["live"][k]["bt"] for k in SPANS}, "pick": pick, "pass": res["pick_pass"]}, indent=0))


if __name__ == "__main__":
    main()
