"""ATLAS late-entry study (night-1215 lane atlaslate). Pre-registered in DESIGN.md (commit d10716df) BEFORE this ran.

RESEARCH ONLY: reads tools/atlas_fills + tools/atlas_more trades and data/NQ_1m.csv; writes results.json next to this file.
Nothing in engine/, live_model*.json, second_model.json or any live config is touched.

    python -X utf8 research/night-1215/atlaslate/late.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
import logging  # noqa: E402
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
from tools import atlas_fills as AF  # noqa: E402
from tools import atlas_more as AMo  # noqa: E402

TICK, PV, COMM = 0.25, 2.0, 1.90
ON_TICKS, LATE_TICKS, EXIT_TICKS = 12, 2, 2          # pre-registered costs (sensitivity: 6 / 4)
AGES = (50, 62, 75, 90, 120)
HEAD_AGE = 62
FIXED_USD = 0.4 * 752.0                                # funded 25K live: funded_room_pct 0.4 x today's room
SPLITS = {"2026 H1": ("2026-01-01", "2026-06-30"), "2026 H2": ("2026-07-01", "2026-12-31")}
VARIANTS = ("E1", "E2", "E2u", "E3", "E4")
MEMBERS = ("EMA", "MD", "SR")


# ------------------------------------------------------------------------------------------------ population
def population():
    U = [u for u in AF.units() if str(u["day"]) >= "2026-01-01"]
    F = AMo.fresh_units()
    for nm in MEMBERS:
        U += [u for u in F.get(nm, []) if str(u["day"]) >= "2026-10-17"]
    T = AF.to_T(U)                                      # one position + max 2 a day (the live ATLAS executor)
    return [t for t in T if str(t["day"]) >= "2026-01-01"]


_B = {}


def bars():
    if not _B:
        B5, B1 = AF._bars()
        _B["B5"], _B["B1"] = B5, B1
        _B["i1"] = {int(x): i for i, x in enumerate(B1.t)}
    return _B["B5"], _B["B1"], _B["i1"]


def levels(t):
    """dir-space levels: o (5m open = intended), E (stored entry = o + 1 tick), S stop, T target, X stored exit."""
    B5, _, _ = bars()
    d = int(t["dir"])
    k = int(np.searchsorted(B5.t, int(t["entry_t"])))
    o = float(B5.o[k]) * d
    E = o + TICK
    S = E - float(t["risk"])
    T = E + float(t["tgt"]) if t.get("tgt") else None
    X = E + float(t["pts"])
    tgt_exit = str(t.get("exit", "")).upper() == "TARGET"
    if not tgt_exit:
        X -= (EXIT_TICKS - 1) * TICK                     # stored has 1 tick on a market / stop exit; ours is 2
    X = max(X, S - EXIT_TICKS * TICK)                     # the structural stop rests in the market: 11 stored HEDGE rows exit far
                                                          # past it (up to -314 pts on a 41-pt stop) = a unit artifact, capped
    return d, o, S, T, X, tgt_exit


def price_at(t, a, stress=False):
    """dir-space price at entry_t + a seconds from 1m bars (central = open + frac x (close - open); stress = the minute's
    adverse extreme). None = no 1m bar."""
    _, B1, i1 = bars()
    d = int(t["dir"])
    et = int(t["entry_t"])
    m, f = divmod(int(a), 60)
    j = i1.get(et + 60 * m)
    if j is None:
        return None
    o1, h1, l1, c1 = float(B1.o[j]), float(B1.h[j]), float(B1.l[j]), float(B1.c[j])
    if stress:
        return h1 * d if d == 1 else -l1                  # the worst price that minute for our side (dir space: high)
    p = o1 if f == 0 else o1 + f / 60.0 * (c1 - o1)
    return p * d


# ------------------------------------------------------------------------------------------------ one trade, one variant
def outcome(t, var, age, on_ticks=ON_TICKS, late_ticks=LATE_TICKS, stress=False):
    """-> None (not traded) or {fill, size_pts, pts (result per micro, dir space, after entry / exit costs), stop_pts}."""
    d, o, S, T, X, _ = levels(t)
    late = age > 45
    if var == "E3" or not late:
        fill = o + on_ticks * TICK                        # on time: the calibrated market entry
        return {"fill": fill, "size_pts": o + TICK - S, "pts": X - fill, "stop_pts": fill - (S - EXIT_TICKS * TICK)}
    if var == "E1":
        return None
    cap = {"E2": 75, "E2u": 75, "E4": 120}[var]
    if age > cap:
        return None
    if int(t["exit_t"]) <= int(t["entry_t"]) + age:      # the model trade already closed (stop or target first): expired
        return None
    p = price_at(t, age, stress=stress)
    if p is None:
        return None
    if var in ("E2", "E2u"):
        if var == "E2" and (p - S <= 0 or (T is not None and T - p <= 0)):
            return None                                   # dd12db0d: price already past the stop / target: held
        if p - S <= 0:
            return None                                   # a market order past the stop: the stop fills at once (no trade)
        fill = p + late_ticks * TICK
        size = max(o + TICK - S, p - S) if var == "E2" else (o + TICK - S)
        return {"fill": fill, "size_pts": size, "pts": X - fill, "stop_pts": fill - (S - EXIT_TICKS * TICK)}
    # E4: adverse-price protection
    L = min(2.0, 0.10 * (o - S))
    if p + TICK - o > L:
        return None                                       # executable too far from the intended entry: expired
    fill = min(p + late_ticks * TICK, o + L)
    if fill - S <= 0:
        return None
    if T is not None and (T - fill) / (fill - S) < 1.0:
        return None
    return {"fill": fill, "size_pts": fill - S, "pts": X - fill, "stop_pts": fill - (S - EXIT_TICKS * TICK)}


def qty_for(risk_usd, size_pts, room=None):
    if room is not None and room < 100:
        return 1
    q = int(risk_usd // (size_pts * PV)) if size_pts > 0 else 0
    return max(0, min(20, q))


def usd(oc, q):
    return q * oc["pts"] * PV - COMM * q


# ------------------------------------------------------------------------------------------------ fixed view
def sessions(lo, hi):
    import pandas as pd
    tt = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])["time"].to_numpy()
    et = pd.to_datetime(tt + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York")
    days = sorted(set(et.strftime("%Y-%m-%d")))
    end = "2026-12-11"
    return [x for x in days if lo <= x <= min(hi, end) and pd.Timestamp(x).dayofweek < 5]


def fixed(rows, nsess):
    pnl = [r for r in rows if r is not None]
    a = np.array(pnl, float) if pnl else np.zeros(0)
    g, l_ = a[a > 0].sum(), -a[a < 0].sum()
    cum = np.cumsum(a) if len(a) else np.zeros(1)
    dd = float((np.maximum.accumulate(np.concatenate([[0], cum])) - np.concatenate([[0], cum])).max())
    return {"trades": int(len(a)), "tpw": round(len(a) / (nsess / 5.0), 2), "pf": round(g / l_, 2) if l_ else None,
            "net": round(float(a.sum())), "per_month": round(float(a.sum()) / nsess * 21), "max_dd": round(dd),
            "worst": round(float(a.min())) if len(a) else 0}


def fixed_rows(T, var, age, p_late=1.0, rng=None, **kw):
    out = []
    for t in T:
        late = (rng.random() < p_late) if rng is not None else p_late >= 1.0
        oc = outcome(t, var, age if late else 0, **kw)
        if oc is None:
            continue
        q = qty_for(FIXED_USD, oc["size_pts"])
        if q < 1:
            continue
        out.append(usd(oc, q))
    return out


# ------------------------------------------------------------------------------------------------ account MC (simplified)
def day_table(T, sess, var, age, **kw):
    """per session: list of (on-time outcome, late outcome) for its trades."""
    by = {s: [] for s in sess}
    for t in T:
        if t["day"] in by:
            by[t["day"]].append((outcome(t, var, 0, **kw), outcome(t, var, age, **kw)))
    return [by[s] for s in sess]


def run_acct(days_tab, p_late, n=2000, horizon=60, funded=True, seed=7):
    rng = np.random.default_rng(seed)
    nd = len(days_tab)
    res = {"blow": 0, "goal": 0, "days_goal": [], "worst_trade": 0.0, "pnl60": []}
    for _ in range(n):
        if funded:
            bal, peak, goal = 635.0, 883.0, 1350.0
            floor_of = lambda pk: min(pk - 1000.0, 100.0)
        else:
            bal, peak, goal = 0.0, 0.0, 1500.0
            floor_of = lambda pk: min(pk - 1000.0, 100.0)
        losses = 0
        done = False
        for s in range(horizon):
            day = days_tab[int(rng.integers(nd))]
            floor = floor_of(peak)
            dpl = 0.0
            for on, la in day:
                oc = la if rng.random() < p_late else on
                if oc is None:
                    continue
                if dpl <= -600.0:
                    break
                room = bal - floor
                q = 1 if losses >= 2 else qty_for(0.4 * room, oc["size_pts"], room)
                if q < 1:
                    continue
                v = usd(oc, q)
                res["worst_trade"] = min(res["worst_trade"], v)
                bal += v
                dpl += v
                losses = losses + 1 if v < 0 else 0
                if bal <= floor:
                    res["blow"] += 1
                    done = True
                    break
            if done:
                break
            peak = max(peak, bal)
            if bal >= goal:
                res["goal"] += 1
                res["days_goal"].append(s + 1)
                done = True
                break
        res["pnl60"].append(bal - (635.0 if funded else 0.0))
    return {"blow_pct": round(100 * res["blow"] / n, 1), "goal_pct": round(100 * res["goal"] / n, 1),
            "med_days_goal": int(np.median(res["days_goal"])) if res["days_goal"] else None,
            "worst_trade": round(res["worst_trade"]), "mean_pnl60": round(float(np.mean(res["pnl60"])))}


# ------------------------------------------------------------------------------------------------ worst case at today's size
def worst_case(T, var, age):
    """largest single stop-out $ at today's funded size (risk $301), central and stress pricing; share > $600 / > $752."""
    out = {}
    for mode in ("central", "stress"):
        losses = []
        for t in T:
            oc = outcome(t, var, age, stress=(mode == "stress"))
            if oc is None or age <= 45 and var != "E3":
                pass
            if oc is None:
                continue
            q = qty_for(FIXED_USD, oc["size_pts"])
            if q < 1:
                continue
            losses.append(q * oc["stop_pts"] * PV + COMM * q)
        a = np.array(losses) if losses else np.zeros(1)
        out[mode] = {"max_stop_usd": round(float(a.max())), "p99": round(float(np.percentile(a, 99))),
                     "gt600": int((a > 600).sum()), "gt752": int((a > 752).sum()), "n": int(len(losses))}
    return out


def late_only(T, var, age, **kw):
    """the recovered late trades alone (fixed $301): how many of the late signals were taken, PF, net."""
    rows = []
    for t in T:
        oc = outcome(t, var, age, **kw)
        if oc is None:
            continue
        q = qty_for(FIXED_USD, oc["size_pts"])
        if q >= 1:
            rows.append(usd(oc, q))
    return rows


def main():
    T = population()
    print(f"population: {len(T)} ATLAS trades 2026 ({T[0]['day']} .. {T[-1]['day']})")
    out = {"design": "research/night-1215/atlaslate/DESIGN.md", "n_trades": len(T), "span": [T[0]["day"], T[-1]["day"]],
           "fixed_usd": FIXED_USD, "splits": {}}
    for sp, (lo, hi) in SPLITS.items():
        TT = [t for t in T if lo <= t["day"] <= hi]
        S = sessions(lo, hi)
        blk = {"n_signals": len(TT), "sessions": len(S), "by_age": {}}
        for age in AGES:
            ab = {}
            for v in VARIANTS:
                rows = fixed_rows(TT, v, age)
                lo_rows = late_only(TT, v, age) if v != "E3" else fixed_rows(TT, "E3", 0)
                ab[v] = {"all_late": fixed(rows, len(S)), "late_trades": fixed(lo_rows, len(S)) if v != "E1" else None}
                if age == HEAD_AGE:
                    # sensitivity: on-time 6 ticks, late +4 ticks
                    ab[v]["sens_on6"] = fixed(fixed_rows(TT, v, age, on_ticks=6), len(S))
                    ab[v]["sens_late4"] = fixed(fixed_rows(TT, v, age, late_ticks=4), len(S))
                    ab[v]["stress_price"] = fixed(fixed_rows(TT, v, age, stress=True), len(S))
                    rng = np.random.default_rng(11)
                    mix = [sum(fixed_rows(TT, v, age, p_late=0.25, rng=rng)) for _ in range(200)]
                    ab[v]["mix25_per_month"] = round(float(np.mean(mix)) / len(S) * 21)
                    ab[v]["worst_case"] = worst_case(TT, v, age)
                    tab = day_table(TT, S, v, age)
                    ab[v]["funded_p100"] = run_acct(tab, 1.0)
                    ab[v]["funded_p25"] = run_acct(tab, 0.25)
                    ab[v]["eval_p100"] = run_acct(tab, 1.0, funded=False)
                    ab[v]["eval_p25"] = run_acct(tab, 0.25, funded=False)
            blk["by_age"][str(age)] = ab
            print(sp, age, " | ".join(f"{v} {ab[v]['all_late']['trades']}t PF {ab[v]['all_late']['pf']} ${ab[v]['all_late']['per_month']}/mo"
                                     for v in VARIANTS))
        out["splits"][sp] = blk
    # how many late signals each late variant keeps at the headline age (and why the rest expire)
    why = {}
    for v in ("E2", "E4"):
        c = {"taken": 0, "closed_first": 0, "too_far_or_past": 0, "size0": 0}
        for t in T:
            if int(t["exit_t"]) <= int(t["entry_t"]) + HEAD_AGE:
                c["closed_first"] += 1
                continue
            oc = outcome(t, v, HEAD_AGE)
            if oc is None:
                c["too_far_or_past"] += 1
            elif qty_for(FIXED_USD, oc["size_pts"]) < 1:
                c["size0"] += 1
            else:
                c["taken"] += 1
        why[v] = c
    out["why_62"] = why
    # adverse move at +62 s in points / share of stop distance (the size of the problem)
    mv = []
    for t in T:
        d, o, S, _, _, _ = levels(t)
        p = price_at(t, HEAD_AGE)
        if p is not None:
            mv.append(((p - o), (p - o) / (o - S), o - S))
    mv = np.array(mv)
    out["move62"] = {"pts_median": round(float(np.median(mv[:, 0])), 2), "pts_p90": round(float(np.percentile(mv[:, 0], 90)), 2),
                     "share_stop_median": round(float(np.median(mv[:, 1])), 3),
                     "share_within_E4_limit": round(float(np.mean(mv[:, 0] + TICK <= np.minimum(2.0, 0.1 * mv[:, 2]))), 3),
                     "stop_pts_median": round(float(np.median(mv[:, 2])), 2)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(out["why_62"]), json.dumps(out["move62"]))


if __name__ == "__main__":
    main()
