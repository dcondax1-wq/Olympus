"""s-litfilters (PREREG.md next to this file). PAPER RESEARCH ONLY: imports engine/lit.py + tools read-only, writes only here.

    python -X utf8 research/foundry/s-litfilters/run.py        -> results.json (+ RESULTS.md written by hand from it)
"""
from __future__ import annotations

import collections
import json
import logging
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
os.chdir(REPO)
logging.disable(logging.WARNING)

from engine import lit  # noqa: E402
from engine.analytics import PLANS, simulate_eval  # noqa: E402
from tools import lit_final as F  # noqa: E402

LIVE = {**lit.DEFAULTS, **json.load(open(os.path.join(REPO, "live_model.json"), encoding="utf-8"))["lit"]}
TICK, PV = lit.TICK, lit.PV
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-10-16"),
         "FRESH": ("2026-10-17", "2026-12-31"), "REF": ("2021-01-01", "2025-12-31")}
_M, _C = F.market(LIVE["ref"], LIVE["extra_boxes"])
ALL = [str(d[0]) for d in _M.days if str(d[0]) >= F.SESS[0]]

LOO = {
    "window": {"window": [[0, 1440]]},
    "disp": {"disp": 0.0},
    "depth": {"depth": 0.0},
    "idm_a": {"idm_a": None},
    "cisd1m": {"cisd1m": None},
    "wait": {"wait": 12},
    "stop_band": {"min_stop": 0.0, "max_stop": 10000.0},
    "min_rr": {"min_rr": 0.0},
    "max_rr": {"max_rr": None},
    "monday": {"monday": False},
    "wk_stop": {"wk_stop": None},
    "t_check": {"t_check": None},
    "be_r": {"be_r": None},
    "be_off": {"be_off": 0.0},
    "max_per_day": {"max_per_day": 2},
}


# ------------------------------------------------------------------------------------------------ features (handbook.py)
def features():
    df = pd.read_csv(os.path.join(REPO, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    df["mins"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    sh = et + pd.Timedelta(hours=6)
    df["day"] = sh.dt.strftime("%Y-%m-%d")
    df["dow"] = sh.dt.dayofweek
    df = df[df["dow"] < 5].reset_index(drop=True)
    df["gm"] = np.where(df["mins"] >= 1080, df["mins"], df["mins"] + 1440)
    v = pd.read_csv(os.path.join(REPO, "data", "VIX_1d.csv"))[["date", "close"]].sort_values("date")
    vd, vv = v["date"].to_numpy(), v["close"].to_numpy(float)
    D = {}
    rth_r, full_r = [], []
    for day, g in df.groupby("day", sort=True):
        gm = g["gm"].to_numpy()
        t = g["time"].to_numpy(np.int64)
        o, h, l, c = (g[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        rth = (gm >= 1980) & (gm < 2400)
        i_v = np.searchsorted(vd, day) - 1
        vix_pct = float((vv[max(0, i_v - 251): i_v + 1] < vv[i_v]).mean()) if i_v >= 20 else np.nan
        rec = {"t": t, "h": h, "l": l, "rth": rth,
               "adr": float(np.mean(rth_r[-20:])) if len(rth_r) >= 20 else np.nan,
               "fdr": float(np.mean(full_r[-20:])) if len(full_r) >= 20 else np.nan,
               "vix_pct": vix_pct, "ot": "?", "ot_dir": 0}
        ri = np.where(rth)[0]
        if len(ri) >= 6:
            k6 = ri[:6]
            hi, lo, op, cl = h[k6].max(), l[k6].min(), o[k6][0], c[k6][-1]
            R = hi - lo
            if R > 0 and op - lo <= 0.10 * R and cl >= lo + 0.75 * R:
                rec["ot"], rec["ot_dir"] = "OD", 1
            elif R > 0 and hi - op <= 0.10 * R and cl <= hi - 0.75 * R:
                rec["ot"], rec["ot_dir"] = "OD", -1
            else:
                rec["ot"] = "other"
        D[day] = rec
        if len(ri) >= 70:
            rth_r.append(h[ri].max() - l[ri].min())
            full_r.append(h.max() - l.min())
    return D


def zfeat(z, D):
    t0 = int(z["entry_t"])
    day = pd.Timestamp(t0, unit="s", tz="UTC").tz_convert("America/New_York") + pd.Timedelta(hours=6)
    r = D.get(day.strftime("%Y-%m-%d"))
    if r is None:
        return None
    done = r["t"] < t0                          # 5m bars that opened before the signal bar = closed by it
    m = done & r["rth"]
    rth_used = (r["h"][m].max() - r["l"][m].min()) / r["adr"] if m.any() and r["adr"] > 0 else 0.0
    full_used = (r["h"][done].max() - r["l"][done].min()) / r["fdr"] if done.any() and r["fdr"] > 0 else 0.0
    poke = float(z["depth_atr"]) * float(z["atr_ext"]) / r["adr"] if r["adr"] > 0 else np.nan
    return {"mod": int(z["mod"]), "dir": int(z["dir"]), "ot": r["ot"], "ot_dir": r["ot_dir"], "rth_used": rth_used,
            "full_used": full_used, "poke": poke, "vix_pct": r["vix_pct"]}


RULES = {
    "R3": lambda f: f["mod"] >= 600 and f["ot"] == "OD" and f["dir"] == -f["ot_dir"],
    "R5": lambda f: 720 <= f["mod"] < 840,
    "R6": lambda f: f["mod"] >= 575 and f["rth_used"] > 1.1,
    "R6g": lambda f: f["full_used"] > 1.1,
    "C1": lambda f: not (f["vix_pct"] > 2 / 3 and 0.05 <= f["poke"] <= 0.10),
}
COMBOS = {"R3": ["R3"], "R5": ["R5"], "R6": ["R6"], "R6g": ["R6g"], "C1": ["C1"], "ALL3": ["R3", "R5", "R6"],
          "ALL3g": ["R3", "R5", "R6", "R6g"], "ALL4": ["R3", "R5", "R6", "C1"]}


# ------------------------------------------------------------------------------------------------ scoring
def costed(T):
    out = []
    for t in T:
        q = int(t.get("qty") or 0)
        x = dict(t)
        extra = q * (PV * TICK * (1 + (t["exit"] != "TARGET")) + 0.50)
        x["pnl"] = round(float(t["pnl"]) - extra, 2)
        x["low"] = round(min(float(t.get("low", t["pnl"])) - extra, x["pnl"]), 2)
        out.append(x)
    return out


def stats(T, span):
    a, z = SPANS[span]
    ss = [d for d in ALL if a <= d <= z]
    TT = [t for t in T if a <= t["day"] <= z]
    p = np.array([t["pnl"] for t in TT]) if TT else np.zeros(0)
    gl = -p[p < 0].sum()
    eq = np.cumsum(p) if len(p) else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(p) else 0.0
    by = collections.defaultdict(float)
    lo = collections.defaultdict(float)
    for t in TT:
        by[t["day"]] += t["pnl"]
        lo[t["day"]] = min(lo[t["day"]], by[t["day"]] - t["pnl"] + t["low"])
    pn = [by.get(d, 0.0) for d in ss]
    ln = [lo.get(d, 0.0) for d in ss]
    plan = PLANS["builder_50k"]
    r10 = [simulate_eval(pn[i:i + 10], plan, ln[i:i + 10]) for i in range(max(0, len(ss) - 9))]
    r60 = [simulate_eval(pn[i:i + 60], plan, ln[i:i + 60]) for i in range(len(ss))]
    done = [r for r in r60 if r["result"] != "OPEN"]
    ps = [r["days"] for r in done if r["result"] == "PASS"]
    return {"n": len(TT), "tpw": round(len(TT) / max(1, len(ss) / 5), 2),
            "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / max(1e-9, len(ss) / 21)), "dd": round(dd),
            "p10": round(100 * sum(r["result"] == "PASS" for r in r10) / len(r10), 1) if r10 else None,
            "f10": round(100 * sum(r["result"] == "FAIL" for r in r10) / len(r10), 1) if r10 else None,
            "pass60": round(100 * len(ps) / len(done), 1) if done else None,
            "pass_med_days": float(np.median(ps)) if ps else None}


def run_one(args):
    name, P = args
    t0 = time.time()
    T = costed(F.run({**LIVE, **P}, sessions=ALL))
    keys = [(t["day"], int(t["entry_t"])) for t in T]
    return name, {sp: stats(T, sp) for sp in SPANS}, keys, [round(t["pnl"], 2) for t in T], round(time.time() - t0)


def main():
    t0 = time.time()
    D = features()
    FZ = {}
    for z in _C:
        f = zfeat(z, D)
        if f is not None:
            FZ[(z["day"], int(z["i"]), int(z["dir"]))] = f
    print("features", len(FZ), "of", len(_C), round(time.time() - t0), "s", flush=True)
    jobs = [("LIVE", {})] + [("loo_" + k, v) for k, v in LOO.items()]
    for nm, rs in COMBOS.items():
        sk = [list(k) for k, f in FZ.items() if any(RULES[r](f) for r in rs)]
        jobs.append(("rule_" + nm, {"skip_keys": sk}))
    with Pool(3) as pool:
        res = {}
        for name, st, keys, pnls, secs in pool.imap_unordered(run_one, jobs):
            res[name] = {"stats": st, "keys": keys, "pnls": pnls}
            print(name, secs, "s", {sp: (st[sp]["n"], st[sp]["net"], st[sp]["pf"]) for sp in SPANS}, flush=True)
    # latest losing streak of LIVE (costed), and how many of its trades each run still takes
    L = res["LIVE"]
    streak = []
    for k, p in zip(reversed(L["keys"]), reversed(L["pnls"])):
        if p < 0:
            streak.append(tuple(k))
        else:
            break
    streak = streak[::-1]
    # longest losing streak since 2026-10-17 (the "recent" run, in case the latest one is short)
    best, cur = [], []
    for k, p in zip(L["keys"], L["pnls"]):
        if k[0] < "2026-07-01":
            continue
        cur = cur + [tuple(k)] if p < 0 else []
        if len(cur) > len(best):
            best = list(cur)
    out = {"meta": {"live": {k: LIVE[k] for k in ("window", "disp", "depth", "idm_a", "cisd1m", "wait", "min_stop", "max_stop",
                                                  "min_rr", "max_rr", "monday", "wk_stop", "t_check", "be_r", "be_off",
                                                  "max_per_day")},
                    "sessions": [ALL[0], ALL[-1]], "spans": SPANS, "secs": round(time.time() - t0),
                    "latest_streak": streak, "longest_streak_since_jul": best},
           "runs": {}}
    for name, r in res.items():
        ks = {tuple(k) for k in r["keys"]}
        out["runs"][name] = {"stats": r["stats"], "skipped_latest_streak": sum(1 for k in streak if k not in ks),
                             "skipped_longest_streak": sum(1 for k in best if k not in ks),
                             "trades_cut_vs_live": len({tuple(k) for k in L["keys"]} - ks),
                             "trades_added_vs_live": len(ks - {tuple(k) for k in L["keys"]})}
    # how many LIVE trades each pre-registered rule touches, by setup minute (descriptive)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("-> results.json", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
