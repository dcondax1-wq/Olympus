"""AEGIS fleet, PREREG addendum B3: out-of-sample check of the ATLAS early-warning line (research only, changes nothing live).

T1 (primary): ATLAS's trades Oct 17 - Dec 3 2026 re-made by its members' own research code (tools/atlas_members, default keys,
EMA span widened to the last bar as the litbase lane did), combined by ATLAS's rules (one position, max 2 a day, EMA > MACD > S/R
on a tie), net R per trade = fleet_sim.net_r, appended to the sim's own 2026 ATLAS stream (to Oct 16).
T2 (secondary): T1 + the PC-reported ATLAS trades Dec 4 - Dec 9 (R as the PC reports it). Live fills the cloud can see are listed
beside their T1 twin (agreement check only).

    python -X utf8 research/aegis/fleet/ew_oos.py      # -> research/aegis/fleet/ew_oos.json
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import fleet_sim as F  # noqa: E402

OUT = os.path.join(HERE, "ew_oos.json")
ET = ZoneInfo("America/New_York")
OOS_FROM = "2026-10-17"
LINES = {"W40": (40, -1.58), "W20": (20, -9.44)}         # results_stress.json N40_fa10 / N20_fa10 (addendum A, post-hoc lines)
PR = {"EMA": 0, "MD": 1, "SR": 2}
NAME = {"EMA": "EMA", "MD": "MACD", "SR": "S/R"}

# live ATLAS fills the cloud can see, Oct 17 - Dec 9 (no account numbers). R = the real R where the source gives it.
LIVE = [
    {"et": "2026-11-06 04:00", "member": "EMA", "dir": -1, "real_r": -1.06, "src": "research/lab/reconcile.json"},
    {"et": "2026-11-17 08:20", "member": "EMA", "dir": -1, "real_r": 6.84, "src": "research/lab/reconcile.json"},
    {"et": "2026-11-18 04:50", "member": "MD", "dir": -1, "real_r": -1.15, "src": "research/lab/reconcile.json"},
    {"et": "2026-12-02 02:30", "member": None, "dir": 1, "real_r": None, "usd": 676.2, "exit": "TARGET",
     "src": "research/fastentry-2026-12-02/recent_fills.json (ATLAS funded, 2 micros)"},
    {"et": "2026-12-09 03:05", "member": "EMA", "dir": -1, "real_r": -1.02, "src": "PC status feed (le-live-ext 'at', Dec 9)"},
    {"et": "2026-12-09 09:30", "member": "MD", "dir": -1, "real_r": -1.016, "src": "PC status feed (board_trades, Dec 9)"},
]
T2_EXTRA = [x for x in LIVE if x["et"] >= "2026-12-04"]


def et_str(ts):
    return dt.datetime.fromtimestamp(int(ts), ET).strftime("%Y-%m-%d %H:%M")


def r_raw(t):
    return F.net_r(t)


def twin_trades():
    """Each member's research trades to the last bar -> ATLAS's combined stream (one position, max 2 a day)."""
    from tools import atlas_members as AM
    from tools import second_ema as SE
    ema0 = SE.trades_of
    SE.trades_of = lambda E, X, span=("2021-11-01", "2026-12-31"): ema0(E, X, span=span)
    allu = []
    for nm in ("EMA", "MD", "SR"):
        t0 = time.time()
        T = AM.trades(nm, json.dumps({"delay": 0}))
        for t in T:
            e, s, x, d = float(t["entry"]), float(t["stop"]), float(t["exit"]), int(t["dir"])
            risk = abs(e - s)
            if risk <= 0:
                continue
            allu.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": d, "src": nm,
                         "risk": risk, "pts": (x - e) * d, "exit": t.get("exit_kind")})
        print(nm, len(T), "trades", round(time.time() - t0), "s", flush=True)
    allu.sort(key=lambda t: (t["entry_t"], PR[t["src"]]))
    out, cur, busy, nday = [], None, 0, 0
    for t in allu:
        if t["day"] != cur:
            cur, busy, nday = t["day"], 0, 0
        if t["entry_t"] < busy or nday >= 2:
            continue
        busy, nday = t["exit_t"], nday + 1
        out.append(t)
    return out


def sim_stream():
    D = F.load()
    out = []
    for i, d in enumerate(D["S"]):
        if d < "2026-01-01":
            continue
        for t in D["base"][i]:
            if t["strat"] == "ATLAS":
                out.append({"day": d, "entry_t": int(t["entry_t"]), "dir": int(t["dir"]), "r": F.net_r(t), "src": t.get("src")})
    return out


def roll(rs, n):
    return np.convolve(np.asarray(rs, float), np.ones(n), "valid") if len(rs) >= n else np.zeros(0)


def check(stream, first_new, n, thr):
    """stream = R list; the line is judged on every window that ends on a trade index >= first_new."""
    cs = roll(stream, n)
    ends = np.arange(n - 1, len(stream))
    m = ends >= first_new
    if not m.any():
        return {"windows": 0}
    c = cs[m]
    e = ends[m]
    hit = np.where(c < thr)[0]
    j = int(e[hit[0]]) if len(hit) else None
    return {"windows": int(m.sum()), "min_sum_R": round(float(c.min()), 2), "last_sum_R": round(float(c[-1]), 2),
            "fired": bool(len(hit)), "fired_at_trade": (j - first_new + 1) if j is not None else None,
            "gap_to_line_R": round(float(c.min() - thr), 2), "fire_index": j}


def stats(rs):
    rs = np.asarray(rs, float)
    if not len(rs):
        return {"n": 0}
    gl = -rs[rs < 0].sum()
    return {"n": int(len(rs)), "sum_R": round(float(rs.sum()), 2), "mean_R": round(float(rs.mean()), 3),
            "pf": round(float(rs[rs > 0].sum() / gl), 2) if gl else None, "win_pct": round(100.0 * float((rs > 0).mean()), 1)}


def main():
    t0 = time.time()
    sim = sim_stream()
    tw = twin_trades()
    for t in tw:
        t["r"] = r_raw(t)
    # overlap check (Jul 1 - Oct 16): the twin vs the sim's own stream
    a, z = "2026-07-01", "2026-10-16"
    S1 = {(t["day"], t["entry_t"], t["dir"]): t["r"] for t in sim if a <= t["day"] <= z}
    T1o = {(t["day"], t["entry_t"], t["dir"]): t["r"] for t in tw if a <= t["day"] <= z}
    both = set(S1) & set(T1o)
    overlap = {"span": f"{a} - {z}", "sim_n": len(S1), "twin_n": len(T1o), "matched": len(both),
               "sim_sum_R": round(sum(S1.values()), 2), "twin_sum_R": round(sum(T1o.values()), 2),
               "matched_mean_abs_diff_R": round(float(np.mean([abs(S1[k] - T1o[k]) for k in both])), 3) if both else None}
    oos = [t for t in tw if t["day"] >= OOS_FROM]
    base = [t["r"] for t in sim]                       # the sim's 2026 stream to Oct 16 (the line's own data)
    t1 = base + [t["r"] for t in oos]
    t2 = t1 + [x["real_r"] for x in T2_EXTRA]
    res = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "oos_from": OOS_FROM,
           "oos_to": max((t["day"] for t in oos), default=None), "bars_end": "2026-12-03", "overlap": overlap,
           "in_sample_2026": stats(base), "oos": stats([t["r"] for t in oos]),
           "oos_by_member": {NAME[m]: stats([t["r"] for t in oos if t["src"] == m]) for m in ("EMA", "MD", "SR")},
           "oos_trades": [{"et": et_str(t["entry_t"]), "member": NAME[t["src"]], "dir": t["dir"], "exit": t["exit"],
                           "risk_pts": round(t["risk"], 2), "r": round(t["r"], 2)} for t in oos],
           "t2_extra": T2_EXTRA, "lines": {}}
    pf = res["oos"].get("pf")
    world = "bad" if (pf is not None and pf < 1.0) else "good"
    res["world"] = world
    for nm, (n, thr) in LINES.items():
        r1 = check(t1, len(base), n, thr)
        r2 = check(t2, len(base), n, thr)
        for r in (r1, r2):
            if r.get("windows"):
                r["outcome"] = ("hit" if world == "bad" else "false alarm") if r["fired"] else ("miss" if world == "bad" else "correct quiet")
        # R of the window's trades after the alarm (for the $ impact; 0 trades when it never fires)
        after = [t1[i] for i in range(r1["fire_index"] + 1, len(t1))] if r1.get("fired") else []
        r1["r_after_alarm"] = round(float(sum(after)), 2)
        r1["n_after_alarm"] = len(after)
        r1.pop("fire_index", None)
        r2.pop("fire_index", None)
        res["lines"][nm] = {"N": n, "threshold_R": thr, "T1": r1, "T2": r2}
    # rolling-40 path at each OOS trade (for the write-up)
    cs = roll(t1, 40)
    res["w40_path"] = [round(float(cs[i - 39]), 2) for i in range(len(base), len(t1))]
    # live vs twin agreement
    rows = []
    for x in LIVE:
        ts = int(dt.datetime.strptime(x["et"], "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp())
        best = None
        for t in tw:
            if t["dir"] == x["dir"] and abs(t["entry_t"] - ts) <= 1800 and (best is None or abs(t["entry_t"] - ts) < abs(best["entry_t"] - ts)):
                best = t
        rows.append({**x, "twin": ({"et": et_str(best["entry_t"]), "member": NAME[best["src"]], "r": round(best["r"], 2),
                                    "exit": best["exit"]} if best else None)})
    res["live_vs_twin"] = rows
    json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, default=float)
    print(json.dumps({k: res[k] for k in ("overlap", "in_sample_2026", "oos", "oos_by_member", "world", "lines")}, indent=1))
    print("live vs twin:")
    for r in rows:
        print(" ", r["et"], r.get("member"), r["dir"], r.get("real_r"), "->", r["twin"])
    print("wrote", OUT, round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
