"""day-1215-regime-revert runner (DESIGN.md, pre-registered). Paper research only; imports nothing that trades.
    python -X utf8 research/day-1215-regime-revert/run.py [--of DAYS_DIR]
Window 2024-01-01..2026-12-11 only (owner override). Walk-forward regime gates, OOS 2025-01..2026-12-11.
Writes results.json + trades_summary tables only (no bars, no ticks)."""
from __future__ import annotations

import collections
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_flow as F  # noqa: E402
from engine import of_hunt as H  # noqa: E402

_sp = importlib.util.spec_from_file_location("amt", os.path.join(ROOT, "research", "day-1215-amt", "amt.py"))
A = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(A)

START, END = "2024-01-01", "2026-12-11"
OOS0 = "2025-01"
PV, COST = 2.0, 2.90
FLOW_SETUPS = {"LT": "AJ", "AKP": "AK", "EXP": "EX", "VCP": "VC", "PBP": "PB"}          # twin -> of_flow cand
HUNT_SETUPS = {"AP": "AB", "DP": "DE", "BP": "VB", "LP": "LV", "ZP": "SZ"}               # twin -> of_hunt cand
AMT_SETUPS = ("ORR", "BALFAIL", "NPOC", "ONI")
VARS = ("gex", "dix", "vix", "vxn", "ts9", "ts3", "vvix", "prng", "onr")
HYP = ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "L")


# ============================================================================================== trades on bars
def bar_trades():
    x = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    t0 = int(pd.Timestamp("2023-11-01", tz="UTC").timestamp())
    x = x[x.time >= t0].reset_index(drop=True)
    B = pd.DataFrame({"t": x.time.astype(np.int64), "o": x.open, "h": x.high, "l": x.low, "c": x.close, "vol": x.volume,
                      "buy": 0.0, "sell": 0.0, "b20": 0.0, "delta": 0.0})
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    S = F.sessions(B, {}, poc_from_bars=True)
    out = collections.defaultdict(list)
    for s in S:
        if not (START <= s["date"] <= END) or float(np.median(s["vol"])) < F.MIN_MED_VOL:
            continue
        for tw, k in FLOW_SETUPS.items():
            for e in F.EVENTS[k](s):
                t = F.so_trade(s, e["e"], e["d"], e["stop"], F.CAPS[k], tw, F.T2R[k], e.get("opp"))
                if t:
                    out[tw].append(dict(date=t["date"], usd=t["usd"], risk=t["risk_pts"]))
                    break
        for tw, k in HUNT_SETUPS.items():
            for e in H.EVENTS[k](s):
                t = H.C.trade(s, e["e"], e["d"], e["stop"], H.CAPS[k], tw)
                if t:
                    out[tw].append(dict(date=t["date"], usd=float(t["usd"]), risk=float(t["risk_pts"])))
                    break
    days = A.load()
    for r in AMT_SETUPS:
        for t in A.trades(days, r):
            if START <= t["day"] <= END:
                out[r].append(dict(date=t["day"], usd=float(t["usd"]), risk=float(t["risk"])))
    sess = sorted(s["date"] for s in S if START <= s["date"] <= END)
    return dict(out), sess, B


# ============================================================================================== regime table
def regime(B, sess):
    g = pd.read_csv(os.path.join(ROOT, "data", "GEX_1d.csv"))[["date", "gex", "dix"]]
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))[["date", "close"]].rename(columns={"close": "vix"})
    n = pd.read_csv(os.path.join(ROOT, "data", "VXN_1d.csv"))[["date", "close"]].rename(columns={"close": "vxn"})
    c = pd.read_csv(os.path.join(ROOT, "data", "CBOE_vol_1d.csv"))
    daily = g.merge(v, on="date", how="outer").merge(n, on="date", how="outer").merge(c, on="date", how="outer")
    daily = daily.sort_values("date").reset_index(drop=True)
    daily["ts9"] = daily.vix9d / daily.vix
    daily["ts3"] = daily.vix / daily.vix3m
    daily = daily.ffill()
    # NQ RTH range and overnight range from bars
    rth = B[(B.wd < 5) & (B.hm >= 930) & (B.hm <= 1555)].groupby("date").agg(h=("h", "max"), l=("l", "min"))
    rth["rng"] = rth.h - rth.l
    rth["atr"] = rth.rng.rolling(20, min_periods=10).mean().shift(1)          # prior 20 days only
    rth["prng"] = rth.rng.shift(1) / rth.atr
    on = {}
    t = B.t.to_numpy(); hm = B.hm.to_numpy(); dd = B.date.to_numpy(); H_ = B.h.to_numpy(); L_ = B.l.to_numpy()
    first = B[(B.hm == 930)].drop_duplicates("date")
    for d, i0 in zip(first.date, first.index):
        lo = np.searchsorted(t, t[i0] - int(15.5 * 3600))
        if i0 - lo >= 30:
            on[d] = H_[lo:i0].max() - L_[lo:i0].min()
    rth["onr"] = pd.Series(on) / rth.atr
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    news = set(ev[ev.event.str.contains("CPI|Non-Farm|FOMC rate decision", regex=True)].date)
    rows = {}
    dl = daily.date.to_numpy()
    for d in sess:
        k = np.searchsorted(dl, d) - 1                                          # strictly before d
        r = daily.iloc[k] if k >= 0 else None
        rows[d] = {"gex": r.gex, "dix": r.dix, "vix": r.vix, "vxn": r.vxn, "ts9": r.ts9, "ts3": r.ts3, "vvix": r.vvix,
                   "prng": rth.prng.get(d, np.nan), "onr": rth.onr.get(d, np.nan), "news": d in news, "pdate": dl[k]}
    return pd.DataFrame.from_dict(rows, orient="index")


# ============================================================================================== gates (walk-forward)
def month_of(d):
    return d[:7]


def trailing_medians(R, month, win=12):
    m0 = pd.Period(month) - win
    lo, hi = str(m0) + "-01", month + "-01"
    w = R[(R.index >= lo) & (R.index < hi)]
    return {v: float(w[v].median()) for v in VARS}


def hyp_pass(row, med, h):
    c = {"H1": row.gex >= med["gex"], "H2": row.ts9 <= med["ts9"], "H3": row.ts3 <= med["ts3"],
         "H4": row.prng <= med["prng"], "H5": row.onr <= med["onr"], "H6": not row.news}
    if h in c:
        return bool(c[h])
    if h == "H7":
        return bool(c["H1"] and c["H6"])
    if h == "H8":
        return bool(sum(c[k] for k in ("H1", "H2", "H3", "H4", "H5")) >= 3 and c["H6"])
    raise KeyError(h)


def cand_gates():
    gs = [("all", None, None), ("H6", None, None)]
    for v in VARS:
        gs += [(v, "hi", None), (v, "lo", None)]
    return gs


def gate_ok(row, med, g):
    v, side, _ = g
    if v == "all":
        return True
    if v == "H6":
        return not row.news
    x = row[v]
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return False
    return bool(x >= med[v]) if side == "hi" else bool(x <= med[v])


def pf(u):
    u = np.asarray(u, float)
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else 0.0)


def walk_forward(trades, R, win=12):
    """{scheme: [trades kept]} for OOS months; plus the L choices per month."""
    months = sorted({month_of(d) for d in R.index if month_of(d) >= OOS0})
    keep = {h: [] for h in HYP + ("U",)}
    choices = {}
    by_m = collections.defaultdict(list)
    for t in trades:
        by_m[month_of(t["date"])].append(t)
    for m in months:
        med = trailing_medians(R, m, win)
        lo = str(pd.Period(m) - win) + "-01"
        train = [t for t in trades if lo <= t["date"] < m + "-01"]
        # learned gate
        best, bscore = None, -1e9
        for g in cand_gates():
            sel = [t["usd"] for t in train if t["date"] in R.index and gate_ok(R.loc[t["date"]], med, g)]
            if len(sel) >= 20 and pf(sel) >= 1.2 and np.mean(sel) > bscore:
                best, bscore = g, float(np.mean(sel))
        choices[m] = None if best is None else f"{best[0]}:{best[1]}" if best[1] else best[0]
        for t in by_m.get(m, []):
            if t["date"] not in R.index:
                continue
            row = R.loc[t["date"]]
            keep["U"].append(t)
            for h in HYP[:-1]:
                if hyp_pass(row, med, h):
                    keep[h].append(t)
            if best is not None and gate_ok(row, med, best):
                keep["L"].append(t)
    return keep, choices


# ============================================================================================== stats
def stats(T, nses):
    if not T:
        return {"n": 0}
    u = np.array([t["usd"] for t in T])
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": len(T), "per_wk": round(len(T) / (nses / 5.0), 2), "win": round(100 * float((u > 0).mean()), 1),
            "pf": round(pf(u), 2) if np.isfinite(pf(u)) else None, "net": round(float(u.sum())),
            "mo": round(float(u.sum()) / (nses / 21.0)), "dd": round(dd)}


def p_mean(T):
    u = np.array([t["usd"] for t in T])
    if len(u) < 3 or u.std(ddof=1) == 0:
        return 1.0
    tt = u.mean() / (u.std(ddof=1) / math.sqrt(len(u)))
    return float(0.5 * math.erfc(tt / math.sqrt(2)))                         # one-sided, normal approx


def p_placebo(T, pool, draws=5000, seed=7):
    if not T or len(pool) <= len(T):
        return 1.0
    rng = np.random.default_rng(seed)
    a = np.array([t["usd"] for t in pool])
    tgt = sum(t["usd"] for t in T)
    hits = sum(1 for _ in range(draws) if a[rng.choice(len(a), len(T), replace=False)].sum() >= tgt)
    return (hits + 1) / (draws + 1)


def holm(ps):
    k = sorted(ps, key=ps.get)
    m, out, run = len(k), {}, 0.0
    for i, n in enumerate(k):
        run = max(run, min(1.0, (m - i) * ps[n]))
        out[n] = round(run, 4)
    return out


def monthly(T):
    by = collections.defaultdict(list)
    for t in T:
        by[month_of(t["date"])].append(t["usd"])
    return {m: {"n": len(u), "net": round(sum(u)), "pf": round(pf(u), 2) if np.isfinite(pf(u)) else None} for m, u in sorted(by.items())}


def eval_speed(T, sess):
    TT = [dict(day=t["date"], usd=t["usd"], risk=t["risk"], low=-t["risk"] * PV - COST) for t in T]
    ds = [d for d in sess if d >= OOS0]
    return {"b25": A.eval_sim(TT, ds, 25000, 1500, 1000), "b50": A.eval_sim(TT, ds, 50000, 3000, 2000)}


def overlap(T):
    try:
        la = A.lit_atlas()
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)}
    days = {t["date"] for t in T}
    lit_days = set(la) if not isinstance(la, tuple) else set(la[0])
    return {"days": len(days), "not_lit_atlas_days": len(days - lit_days),
            "share_new": round(len(days - lit_days) / len(days), 2) if days else None}


def footprint(R, days_dir):
    """Real order-flow versions on the restored real days (all inside OOS): ungated vs each pre-registered H gate.
    Descriptive only (DESIGN.md)."""
    Bf, fps = H.load(days_dir)
    if Bf is None:
        return {"err": "no real order-flow days at " + days_dir}
    S = F.sessions(Bf, fps)
    tr = collections.defaultdict(list)
    nd = 0
    for s in S:
        a, b = F.day(s), H.day(s)
        if a.get("thin") or b.get("thin"):
            continue
        nd += 1
        for k in ("AJ", "AS", "AK", "EX", "VC", "PB"):
            if a.get(k):
                tr[k].append(dict(date=s["date"], usd=float(a[k]["usd"]), risk=float(a[k]["risk_pts"])))
        for k in ("AB", "DE", "VB", "LV", "SZ"):
            if b.get(k):
                tr[k].append(dict(date=s["date"], usd=float(b[k]["usd"]), risk=float(b[k]["risk_pts"])))
    out = {"days": nd, "first": S[0]["date"], "last": S[-1]["date"], "rules": {}}
    meds = {}
    for k, T in sorted(tr.items()):
        row = {"U": stats(T, nd)}
        for h in HYP[:-1]:
            keep = []
            for t in T:
                if t["date"] not in R.index:
                    continue
                m = month_of(t["date"])
                meds.setdefault(m, trailing_medians(R, m, 12))
                if hyp_pass(R.loc[t["date"]], meds[m], h):
                    keep.append(t)
            row[h] = stats(keep, nd)
        out["rules"][k] = row
    return out


def main(argv):
    trades, sess, B = bar_trades()
    R = regime(B, sess)
    oos_sess = [d for d in sess if d >= OOS0]
    n25 = sum(1 for d in oos_sess if d < "2026"); n26 = len(oos_sess) - n25
    res = {"window": [START, END], "oos": [OOS0, END], "sessions": len(sess), "oos_sessions": len(oos_sess),
           "setups": {}, "regime_coverage": {v: int(R[v].notna().sum()) for v in VARS}}
    ps, rows = {}, {}
    for k, T in sorted(trades.items()):
        T = sorted(T, key=lambda t: t["date"])
        r = {"all_2024_26": stats(T, len(sess)), "monthly": monthly(T)}
        # descriptive WHEN: monthly $ vs monthly regime means (all months 2024-26; not used for selection)
        mm = pd.DataFrame(r["monthly"]).T
        Rm = R[list(VARS)].apply(pd.to_numeric, errors="coerce").groupby(R.index.str[:7]).mean()
        j = mm.join(Rm, how="inner")
        r["month_corr"] = {v: round(float(j["net"].astype(float).corr(j[v])), 2) for v in VARS} if len(j) > 6 else {}
        # day-level: mean $ above / below full-window median of each var (descriptive only)
        dl = pd.DataFrame(T).set_index("date").join(R, how="inner")
        r["day_split"] = {}
        for v in VARS:
            x = pd.to_numeric(dl[v], errors="coerce")
            md = x.median()
            r["day_split"][v] = [round(float(dl.usd[x >= md].mean()), 1), round(float(dl.usd[x < md].mean()), 1)]
        r["day_split"]["news"] = [round(float(dl.usd[dl.news.astype(bool)].mean()), 1) if dl.news.any() else None,
                                  round(float(dl.usd[~dl.news.astype(bool)].mean()), 1)]
        keep, ch = walk_forward(T, R, 12)
        keep6, _ = walk_forward(T, R, 6)
        r["L_choices"] = ch
        r["oos"] = {}
        for h, KT in keep.items():
            s = stats(KT, len(oos_sess))
            s["y2025"] = stats([t for t in KT if t["date"] < "2026"], n25)
            s["y2026"] = stats([t for t in KT if t["date"] >= "2026"], n26)
            s["p_mean"] = round(p_mean(KT), 4) if KT else 1.0
            if h != "U":
                s["p_placebo"] = round(p_placebo(KT, keep["U"]), 4)
                ps[f"{k}|{h}"] = s["p_mean"]
            r["oos"][h] = s
        r["oos6_L"] = stats(keep6["L"], len(oos_sess))
        r["oos6_H"] = {h: stats(keep6[h], len(oos_sess)) for h in HYP[:-1]}
        rows[k] = (keep, r)
        res["setups"][k] = r
    hp = holm(ps)
    res["holm"] = hp
    surv, leads = [], []
    for kh, p in ps.items():
        k, h = kh.split("|")
        s = res["setups"][k]["oos"][h]
        both = s["y2025"].get("net", 0) > 0 and s["y2026"].get("net", 0) > 0 and \
            (s["y2025"].get("pf") or 0) >= 1.2 and (s["y2026"].get("pf") or 0) >= 1.2
        ok_freq = s.get("per_wk", 0) >= 0.5
        if hp[kh] < 0.05 and both and ok_freq and (s.get("pf") or 0) >= 1.2:
            surv.append(kh)
        elif (s.get("pf") or 0) >= 1.3 and s.get("p_placebo", 1) < 0.05 and both:
            leads.append(kh)
    res["survivors"], res["leads"] = surv, leads
    for kh in surv + leads:
        k, h = kh.split("|")
        KT = rows[k][0][h]
        res["setups"][k]["oos"][h]["eval"] = eval_speed(KT, sess)
        res["setups"][k]["oos"][h]["overlap"] = overlap(KT)
    for k in res["setups"]:
        res["setups"][k]["oos"]["U"]["eval"] = eval_speed(rows[k][0]["U"], sess)
        res["setups"][k]["oos"]["U"]["overlap"] = overlap(rows[k][0]["U"])
    dd = argv[argv.index("--of") + 1] if "--of" in argv else os.path.join(ROOT, "data", "pc_days")
    res["footprint"] = footprint(R, dd)
    # regime table, monthly means only (derived, no raw data dump)
    res["regime_monthly"] = R[list(VARS)].apply(pd.to_numeric, errors="coerce").groupby(R.index.str[:7]).mean().round(3).to_dict(orient="index")
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    print("survivors", surv, "leads", leads)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
