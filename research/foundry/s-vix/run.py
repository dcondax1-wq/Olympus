"""s-vix: VIX / VXN / term-structure rules for NQ, exactly as PREREG.md (commit 0e7ab6bb). Paper research only.

    python -X utf8 research/foundry/s-vix/run.py                    # full run (~15-25 min on 4 CPUs)
    python -X utf8 research/foundry/s-vix/run.py --placebo 40 --paths 300   # quick look
Writes results.json + trades_<id>.csv; RESULT.md is written by hand from the printed numbers.
Re-runs unchanged on newer data (new bars / VIX rows in data/): same command.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

IBDIR = os.path.join(ROOT, "research", "foundry", "s-ibext")
sys.path.insert(0, IBDIR)                     # s-ibext's mffu_sim (= s-funded/sprop/mffu_sim.py, byte-identical)
_spec = importlib.util.spec_from_file_location("ibrun", os.path.join(IBDIR, "run.py"))
IB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(IB)

TICK = 0.25
PREREG_COMMIT = "0e7ab6bb"
N_VARIANTS = 15
EXTRA = ("post-fresh Dec18-22", "2026-12-18", "2026-12-22")
PV = {"NQ": 2.0, "ES": 5.0}

MAIN = {"V1": {"thr": 0.15}, "V2": {"z": 1.0}, "V3": {"pct": 0.20}, "V4": {"drop": -0.05}, "V5": {"lo": 0.5, "hi": 2.0}}
NEIGH = {"V1": [{"thr": 0.10}, {"thr": 0.20}], "V2": [{"z": 0.5}, {"z": 1.5}], "V3": [{"pct": 0.10}, {"pct": 0.30}],
         "V4": [{"drop": -0.03}, {"drop": -0.07}], "V5": [{"lo": 0.75, "hi": 1.5}, {"lo": 1 / 3, "hi": 3.0}]}
NAMES = {"V1": "VIX 1-day spike (+15%) -> NQ long next session", "V2": "VXN-VIX gap z>=1 -> opening-drive continuation",
         "V3": "low VIX (<=20th pct of 1y) -> 30-min ORB, 2R", "V4": "VIX/VIX3M one-day drop <= -0.05 -> NQ long next session",
         "V5": "s-ibext with volatility-managed size (Moreira-Muir, VXN)"}
SOURCES = {"V1": "Whaley 2000; Connors & Alvarez, Short Term Trading Strategies That Work",
           "V2": "Gao, Han, Li, Zhou 2018 (intraday momentum, stronger in high vol); VXN-VIX tech-fear spread",
           "V3": "Crabel, Day Trading with Short Term Price Patterns (contraction -> expansion)",
           "V4": "Simon & Campasano 2014; Fassas & Hourvouliades 2019 (VIX term structure)",
           "V5": "Moreira & Muir 2017 'Volatility-managed portfolios' on s-ibext (PREREG 043650cd)"}


# ------------------------------------------------------------------------------------------- data
def vol_context(days: pd.DatetimeIndex) -> pd.DataFrame:
    """For each trading day D: the CBOE values of the last cash date strictly before D (known at 09:30 D)."""
    v = H.context_1d("VIX")["close"].rename("vix")
    x = H.context_1d("VXN")["close"].rename("vxn")
    c = H.context_1d("CBOE_vol")["vix3m"].rename("vix3m")
    # each series on its OWN dates (VIX / VXN / VIX3M files miss different days; a NaN inside a rolling window used to blank
    # the window for weeks), then joined; a missing day carries the last known value forward
    v, x, c = v.dropna(), x.dropna(), c.dropna()
    f = pd.concat([v, x, c], axis=1, sort=True).sort_index()
    f = f[f.index >= "2020-09-01"].ffill()
    f["vix_chg"] = v / v.shift(1) - 1
    s = (x - v).dropna()
    f["gap_z"] = (s - s.rolling(60).mean()) / s.rolling(60).std()
    f["vix_pct"] = v.rolling(252, min_periods=200).apply(lambda a: float((a <= a[-1]).mean()), raw=True)
    tsr = (v / c).dropna()
    f["ts"] = tsr
    f["ts_chg"] = tsr - tsr.shift(1)
    f["vxn_med"] = x.rolling(252, min_periods=200).median()
    f = f.dropna(subset=["vix"])
    f["cash_date"] = f.index
    left = pd.DataFrame({"day": pd.DatetimeIndex(days)}).sort_values("day")
    out = pd.merge_asof(left, f.reset_index(drop=True).sort_values("cash_date"), left_on="day", right_on="cash_date",
                        allow_exact_matches=False)
    return out.set_index("day")


def build(sym):
    b = H.load_bars(sym, "5m")
    r = b[b.rth]
    d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d["rng"] = d.h - d.l
    d["adr20"] = d.rng.rolling(20).mean().shift(1)
    d = d.join(vol_context(d.index))
    return b, d


def rth_groups(b):
    r = b[b.rth]
    for day, g in r.groupby("day"):
        yield day, g


# ------------------------------------------------------------------------------------------- signals
def _open_long(b, d, mask_col_fn):
    out = []
    for day, g in rth_groups(b):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not np.isfinite(D.adr20) or not mask_col_fn(D):
            continue
        mod = g["mod"].to_numpy()
        if mod[0] != 570:
            continue
        sp = 0.5 * D.adr20
        out.append({"time": int(g["t"].iloc[0]), "side": 1, "stop_pts": sp, "risk_sig": sp})
    return pd.DataFrame(out)


def sig_v1(b, d, thr):
    return _open_long(b, d, lambda D: np.isfinite(D.vix_chg) and D.vix_chg >= thr)


def sig_v4(b, d, drop):
    return _open_long(b, d, lambda D: np.isfinite(D.ts_chg) and D.ts_chg <= drop)


def sig_v2(b, d, z):
    out = []
    for day, g in rth_groups(b):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not (np.isfinite(D.gap_z) and D.gap_z >= z):
            continue
        mod = g["mod"].to_numpy()
        if mod[0] != 570:
            continue
        first = g[mod < 600]
        nxt = g[mod == 600]
        if len(first) < 6 or len(nxt) == 0:
            continue
        mv = first["close"].iloc[-1] - first["open"].iloc[0]
        if mv == 0:
            continue
        side = 1 if mv > 0 else -1
        stop = first["low"].min() - TICK if side == 1 else first["high"].max() + TICK
        risk = abs(first["close"].iloc[-1] - stop)
        if risk < TICK:
            continue
        out.append({"time": int(nxt["t"].iloc[0]), "side": side, "stop": stop, "risk_sig": risk})
    return pd.DataFrame(out)


def sig_v3(b, d, pct):
    out = []
    for day, g in rth_groups(b):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not (np.isfinite(D.vix_pct) and D.vix_pct <= pct):
            continue
        mod = g["mod"].to_numpy()
        if mod[0] != 570:
            continue
        orb = mod < 600
        if orb.sum() < 6:
            continue
        hi, lo = g["high"].to_numpy()[orb].max(), g["low"].to_numpy()[orb].min()
        t = g["t"].to_numpy(); c = g["close"].to_numpy()
        for i in np.flatnonzero((mod >= 600) & (mod <= 715)):
            side = 1 if c[i] > hi else (-1 if c[i] < lo else 0)
            if side == 0:
                continue
            stop = lo - TICK if side == 1 else hi + TICK
            risk = abs(c[i] - stop)
            out.append({"time": int(t[i]) + 300, "side": side, "stop": stop, "target": c[i] + side * 2.0 * risk,
                        "risk_sig": risk})
            break
    return pd.DataFrame(out)


_IBCACHE = {}


def sig_v5(b, d, lo, hi, sym="NQ"):
    if sym not in _IBCACHE:
        bi, di = IB.build(sym)
        _IBCACHE[sym] = IB.signals(bi, di, **IB.MAIN)
    s = _IBCACHE[sym].copy()
    day = pd.to_datetime(s["sig_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    day = (day + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    w = (d["vxn_med"] / d["vxn"]).reindex(day.values).to_numpy()
    s["w"] = np.clip(np.where(np.isfinite(w), w, 1.0), lo, hi)
    return s


SIG = {"V1": sig_v1, "V2": sig_v2, "V3": sig_v3, "V4": sig_v4, "V5": sig_v5}


def with_qty(sig, mode, pv):
    s = sig.copy()
    if len(s) == 0:
        s["qty"] = []
        return s
    w = s["w"].to_numpy() if "w" in s else 1.0
    if mode == "250":
        s["qty"] = np.clip(np.floor(250.0 * w / (s["risk_sig"] * pv)), 1, 40)
    else:
        s["qty"] = float(mode)
    return s


def simcols(s):
    return [c for c in ("time", "side", "stop", "stop_pts", "target", "qty") if c in s]


def sim(sig, sym):
    if len(sig) == 0:
        return pd.DataFrame(columns=["day", "usd", "pts", "risk_pts", "entry_t", "exit_t", "side", "entry", "qty", "r"])
    return H.simulate(sig[simcols(sig)], sym, eod_mod=955)


# ------------------------------------------------------------------------------------------- stats
def period_rows(tr, sym):
    if len(tr) == 0:
        return [{"name": p[0], "trades": 0, "per_week": 0.0, "pf": None, "net": 0.0, "usd_month": 0.0, "max_dd": 0.0,
                 "win_pct": None} for p in H.PERIODS + [EXTRA, ("ALL",)]], None
    st = H.stats(tr, "usd", periods=H.PERIODS + [EXTRA], sym=sym)
    rows = []
    for name in [p[0] for p in H.PERIODS] + [EXTRA[0], "ALL"]:
        r = st.loc[name]
        rows.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]),
                     "pf": None if pd.isna(r["PF"]) else float(r["PF"]), "net": float(r["net$"]), "usd_month": float(r["$/mo"]),
                     "max_dd": float(r["maxDD$"]), "win_pct": None if pd.isna(r["win%"]) else float(r["win%"])})
    return rows, st


def combined(tr, a, z):
    if len(tr) == 0:
        return {"trades": 0, "net": 0.0, "pf": None}
    d = pd.to_datetime(tr["day"].astype(str))
    x = tr.loc[((d >= a) & (d <= z)).to_numpy(), "usd"].to_numpy(float)
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return {"trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": round(float(g / l), 2) if l else None}


def month_share(tr):
    if len(tr) == 0:
        return None, None
    d = pd.to_datetime(tr["day"].astype(str))
    k = (d <= pd.Timestamp(H.END)).to_numpy()
    m = tr.loc[k, "usd"].groupby(d[k].dt.to_period("M").values).sum()
    tot = m.sum()
    return (round(float(m.max() / tot), 3) if tot > 0 else None), str(m.idxmax())


# ------------------------------------------------------------------------------------------- one strategy
def run_one(args):
    vid, n_placebo = args
    b, d = build("NQ")
    sig = SIG[vid](b, d, **MAIN[vid])
    out = {"id": f"s-vix-{vid}", "name": NAMES[vid], "source": SOURCES[vid], "family": "volatility (VIX / VXN / term)",
           "data": "NQ 5m 2021-10-18..2026-12-22; ES 5m 2025-04-14..; VIX/VXN/VIX3M daily (CBOE)", "params": MAIN[vid],
           "prereg_commit": PREREG_COMMIT, "variants": N_VARIANTS, "signals": int(len(sig))}
    s250, s1 = with_qty(sig, "250", 2.0), with_qty(sig, "1", 2.0)
    tr = sim(s250, "NQ")
    t1 = sim(s1, "NQ")
    out["periods"], st = period_rows(tr, "NQ")
    out["periods_1mnq"], _ = period_rows(t1, "NQ")
    out["2021-25"], out["2026"] = combined(tr, "2021-10-18", "2025-12-31"), combined(tr, "2026-01-01", "2026-12-22")
    out["by_year"] = st.attrs["by_year"] if st is not None else {}
    out["avg_micros_250"] = round(float(tr["qty"].mean()), 2) if len(tr) else None
    out["median_stop_pts"] = round(float(tr["risk_pts"].median()), 1) if len(tr) else None
    if vid == "V5":                         # the same trades unscaled (s-ibext main at $250)
        base = sim(with_qty(sig.drop(columns=["w"]), "250", 2.0), "NQ")
        out["unscaled_s_ibext"] = {"periods": period_rows(base, "NQ")[0], "2021-25": combined(base, "2021-10-18", "2025-12-31"),
                                   "2026": combined(base, "2026-01-01", "2026-12-22")}
    if len(tr):
        tr.drop(columns=["et"], errors="ignore").to_csv(os.path.join(HERE, f"trades_{vid}.csv"), index=False)
    kw = {"eod_mod": 955}
    if len(sig) >= 5:
        ps = H.placebo(s250[simcols(s250)], "NQ", n_placebo, "direction", sim_kw=kw)
        pt = H.placebo(s250[simcols(s250)], "NQ", n_placebo, "time", sim_kw=kw)
    else:
        ps = pt = {"p": 1.0}
    out["placebo"] = {"side": ps, "time": pt}
    out["placebo_p_side"], out["placebo_p_time"] = ps["p"], pt["p"]
    dly = H.daily(tr) if len(tr) else None
    out["dsr1"] = H.deflated_sharpe(dly, 1)["dsr"] if dly is not None else 0.0
    dn = H.deflated_sharpe(dly, N_VARIANTS) if dly is not None else {"dsr": 0.0}
    out["dsr"], out["dsr_detail"] = dn["dsr"], dn
    out["month_share_max"], out["month_share_month"] = month_share(tr)
    nb = {}
    for p in NEIGH[vid]:
        t2 = sim(with_qty(SIG[vid](b, d, **p), "250", 2.0), "NQ")
        nb[json.dumps(p)] = {"params": p, "periods": period_rows(t2, "NQ")[0], "2021-25": combined(t2, "2021-10-18", "2025-12-31"),
                             "2026": combined(t2, "2026-01-01", "2026-12-22")}
    out["neighbours"] = nb
    be, de = build("ES")
    se = SIG[vid](be, de, **MAIN[vid], **({"sym": "ES"} if vid == "V5" else {}))
    te = sim(with_qty(se, "250", 5.0), "ES")
    out["es"] = {"net": combined(te, "2025-04-14", "2026-12-22")["net"], "pf": combined(te, "2025-04-14", "2026-12-22")["pf"],
                 "trades": int(len(te)), "periods": period_rows(te, "ES")[0], "note": "ES 5m starts 2025-04-14 (all ES data)"}
    out["corr_live"] = H.corr_with_current(dly) if dly is not None else None
    # ---- CG-1
    P = out["periods"]
    c26 = out["2026"]
    cg = {"periods": all(p["net"] > 0 for p in P[:3]) and c26["net"] > 0,
          "placebo": ps["p"] <= 0.05 and pt["p"] <= 0.05,
          "sharpe": (out["dsr1"] or 0) >= 0.95,
          "es": out["es"]["net"] > 0,
          "neighbours": all(v["2021-25"]["net"] > 0 for v in nb.values()),
          "month_share": out["month_share_max"] is not None and out["month_share_max"] <= 0.40}
    out["cg1"] = cg
    out["cg1_pass"] = all(cg.values())
    nb_pos = cg["neighbours"]
    all_pos = all(p["net"] > 0 for p in P[:4])
    strong = (all_pos and all((p["pf"] or 0) >= 1.15 for p in P[:4]) and ps["p"] < 0.05 and pt["p"] < 0.05
              and (out["dsr"] or 0) >= 0.95 and cg["es"] and nb_pos and cg["month_share"])
    watch = (all_pos and (out["2021-25"]["pf"] or 0) >= 1.10 and (c26["pf"] or 0) >= 1.10
             and min(ps["p"], pt["p"]) < 0.10 and nb_pos)
    out["verdict_old"] = "STRONG" if strong else ("WATCH" if watch else "FAIL")
    out["verdict"] = "CG-1 PASS" if out["cg1_pass"] else "FAIL"
    why = []
    for p in P[:3]:
        if p["net"] <= 0:
            why.append(f"{p['name']} net ${p['net']:,.0f} ({p['trades']} tr)")
    if c26["net"] <= 0:
        why.append(f"2026 net ${c26['net']:,.0f}")
    if not cg["placebo"]:
        why.append(f"placebo side {ps['p']} / time {pt['p']}")
    if not cg["sharpe"]:
        why.append(f"DSR(n=1) {out['dsr1']}")
    if not cg["es"]:
        why.append(f"ES ${out['es']['net']:,.0f}")
    if not nb_pos:
        why.append("neighbour 2021-25 <= 0: " + ", ".join(f"{k} ${v['2021-25']['net']:,.0f}" for k, v in nb.items()
                                                          if v["2021-25"]["net"] <= 0))
    if not cg["month_share"]:
        why.append(f"best month {out['month_share_max']}")
    out["why"] = "; ".join(why) if why else "passes all six CG-1 rules"
    out["prop_note"] = "fits every MFFU account (intraday, flat 15:55 ET)"
    return vid, out, tr


def mffu(tr, paths):
    tr = tr.copy()
    tr["day"] = pd.to_datetime(tr["day"].astype(str))
    tr["mae"] = IB.mae_pts(tr, "NQ")
    cal = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(H.day_table("NQ").index) if x >= pd.Timestamp("2021-10-18")]
    IB.EVAL_DAYS, IB.FUND_DAYS = 60, 126
    jobs = [((pool, "risk"), tr, cal, start, "risk", paths) for pool, start in (("MAIN", None), ("RECENT", "2026-01-01"))]
    res = dict(map(IB.sim_cell, jobs))
    m = res[("MAIN", "risk")]
    ev = {"p50k": m["B50"]["p_pass"], "days50k": m["B50"]["pass_days_med"], "p25k": m["B25"]["p_pass"],
          "days25k": m["B25"]["pass_days_med"], "pR25k": m["R25"]["p_pass"], "daysR25k": m["R25"]["pass_days_med"]}
    return ev, {f"{p}|{s}": v for (p, s), v in res.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebo", type=int, default=300)
    ap.add_argument("--paths", type=int, default=2000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    ids = [x for x in MAIN if not a.only or x in a.only.split(",")]
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run_one, [(v, a.placebo) for v in ids]))
    results = []
    for vid, out, tr in res:
        if len(tr) >= 20:                     # MFFU numbers shown for every rule with trades (the gate does not use them)
            out["eval"], out["mffu"] = mffu(tr, a.paths if out["cg1_pass"] else max(300, a.paths // 5))
        else:
            out["eval"] = None
        results.append(out)
        P = out["periods"]
        print(f"\n== {vid} {out['name']}  signals {out['signals']}")
        for p in P:
            print(f"   {p['name']:22} tr {p['trades']:4} /wk {p['per_week']:5} PF {p['pf']} net ${p['net']:,.0f} "
                  f"$/mo {p['usd_month']:,.0f} DD ${p['max_dd']:,.0f}")
        print("   2021-25", out["2021-25"], "2026", out["2026"], "by year", out["by_year"])
        print("   placebo side", out["placebo_p_side"], "time", out["placebo_p_time"], "DSR1", out["dsr1"], "DSR15", out["dsr"],
              "month", out["month_share_max"], out["month_share_month"])
        print("   neighbours", {k: (v["2021-25"], v["2026"]) for k, v in out["neighbours"].items()})
        print("   ES", out["es"]["net"], out["es"]["pf"], out["es"]["trades"], "corr", out["corr_live"])
        print("   eval", out["eval"])
        if "unscaled_s_ibext" in out:
            u = out["unscaled_s_ibext"]
            print("   unscaled s-ibext 2021-25", u["2021-25"], "2026", u["2026"])
        print("   CG-1", out["cg1"], "->", out["verdict"], "| old", out["verdict_old"], "|", out["why"])
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
