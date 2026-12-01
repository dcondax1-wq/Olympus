"""Skeptic checks on the exits-lit V4 afternoon 3R cap. Research only; reads the repo, writes only in this folder.

python -X utf8 skeptic.py  -> skeptic.json + printout
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_run as L  # noqa: E402  (copy of exits-lit/run.py; sets up the extended sessions)
import numpy as np  # noqa: E402

E = L.E
TICK = L.TICK
V4 = {"late": {"at": 840, "rr": 3.0}}
OUT = {}


def span(day):
    return "H1" if "2026-01-01" <= day <= "2026-06-30" else "H2" if day >= "2026-07-01" else "2021-25"


def et(ts):
    return (dt.datetime.utcfromtimestamp(ts) - dt.timedelta(hours=5)).strftime("%H:%M")  # EST approx (labels only)


# ---------------------------------------------------------------- 1. per-trade detail of the changed trades (LIT size $)
U0 = L.units({})
U4 = L.units(V4)
L0, B0 = L.summary(U0)
L4, B4 = L.summary(U4)
b0 = {l["entry_t"]: l for l in L0}
u0 = {u["entry_t"]: u for u in U0}
rows = []
for l, u in zip(L4, U4):
    x = u0[u["entry_t"]]
    if x["exit"] != u["exit"] or abs(x["pts"] - u["pts"]) > 1e-6:
        rows.append({"day": u["day"], "span": span(u["day"]), "live": x["exit"], "v4": u["exit"],
                     "live_R": round(x["pts"] / x["risk"], 2), "v4_R": round(u["pts"] / u["risk"], 2),
                     "d_usd": round(l["pnl"] - b0[u["entry_t"]]["pnl"]), "exit_live": et(x["exit_t"]), "exit_v4": et(u["exit_t"])})
OUT["changed_trades"] = rows
print("changed trades (LIT size, costed):")
for r in rows:
    print("  ", r)

by = collections.defaultdict(list)
for r in rows:
    by[r["span"]].append(r["d_usd"])
OUT["by_span"] = {k: {"n": len(v), "sum": sum(v), "pos": sum(1 for z in v if z > 0), "neg": sum(1 for z in v if z < 0),
                      "drop_best1": sum(sorted(v)[:-1]), "drop_best2": sum(sorted(v)[:-2])} for k, v in by.items()}
yr = collections.defaultdict(int)
for r in rows:
    if r["span"] == "2021-25":
        yr[r["day"][:4]] += r["d_usd"]
OUT["by_year_2021_25"] = dict(sorted(yr.items()))
fresh = [r for r in rows if r["day"] >= "2026-10-30"]
OUT["fresh_since_2026_10_30"] = fresh
print("by span:", json.dumps(OUT["by_span"]))
print("2021-25 by year:", OUT["by_year_2021_25"])
print("changed trades after 2026-10-30 (the only data unseen when 14:00/3R was named):", fresh)


# ---------------------------------------------------------------- 2. execution stress
def costed_x(U, ent_extra=0, mkt_extra=0, tgt_extra=0):
    """lane overlay (+1 tick entry, +1 tick non-target exit, +0.25 pt commission) plus extra ticks per side."""
    out = []
    for u in U:
        x = dict(u)
        is_t = str(u["exit"]).startswith("TARGET")
        ent = TICK * (1 + ent_extra)
        ext = TICK * (tgt_extra if is_t else 1 + mkt_extra)
        x["pts"] = round(u["pts"] - ent - ext - 0.25, 4)
        x["w1"] = round(u["w1"] - ent, 4)
        x["legs"] = [(1.0, x["pts"])]
        out.append(x)
    return out


def net_by_span(U):
    S = L.lit_stats(E.lit_size(U))
    return {sp: S[sp]["net"] for sp in S}


stress = {}
for nm, kw in {"lane_base": {}, "+1t_each_side": dict(ent_extra=1, mkt_extra=1, tgt_extra=1),
               "+2t_each_side": dict(ent_extra=2, mkt_extra=2, tgt_extra=2),
               "+2t_market_exits_only": dict(mkt_extra=2)}.items():
    a, b = net_by_span(costed_x(U0, **kw)), net_by_span(costed_x(U4, **kw))
    stress[nm] = {sp: b[sp] - a[sp] for sp in a}
OUT["stress_delta"] = stress
print("stress (V4 minus live, LIT size $):", json.dumps(stress))

# target must TRADE THROUGH by 1 tick to count as filled (both live and V4)
_orig = L.manage


def manage_tt(X, BX, fill, d, entry, stop, tg, s_day, risk, day):
    return _orig(X, BX, fill, d, entry, stop, tg + TICK, s_day, risk, day)


def units_tt(X):
    L.manage = manage_tt
    try:
        U = L.units(X)
    finally:
        L.manage = _orig
    for u in U:  # the fill price is the target, not target + 1 tick
        if str(u["exit"]).startswith("TARGET"):
            u["pts"] = round(u["pts"] - TICK, 4)
    return U


U0t, U4t = units_tt({}), units_tt(V4)
a, b = net_by_span(L.costed(U0t)), net_by_span(L.costed(U4t))
OUT["trade_through_delta"] = {sp: b[sp] - a[sp] for sp in a}
OUT["trade_through_live_net"] = a
print("target needs 1-tick trade-through (V4 minus live):", OUT["trade_through_delta"])


# ---------------------------------------------------------------- 3. neighbour grid (robustness, not a pick)
grid = {}
for at in (780, 810, 840, 870, 900):
    for rr in (2.0, 2.5, 3.0, 3.5, 4.0):
        U = L.units({"late": {"at": at, "rr": rr}})
        n = net_by_span(L.costed(U))
        base = net_by_span(L.costed(U0))
        grid[f"{at // 60:02d}:{at % 60:02d}_{rr}R"] = {sp: n[sp] - base[sp] for sp in n}
OUT["grid_delta"] = grid
print("neighbour grid (V minus live, LIT size $, H1 / H2 / 2021-25):")
for k, v in grid.items():
    print(f"   {k:12s} {v['H1']:>7} {v['H2']:>7} {v['2021-25']:>7}")
allpos = [k for k, v in grid.items() if v["H1"] > 0 and v["H2"] > 0 and v["2021-25"] >= 0]
OUT["grid_all_three_positive"] = allpos
print("cells positive in all three spans:", len(allpos), "of", len(grid), allpos)

# ---------------------------------------------------------------- 4. look-ahead probe: bar timing of the cut
c = E.ctx()
for tf in (60, 300):
    B = c[tf].B
    k = 1000
    print(f"tf {tf}: B.t[k] {dt.datetime.utcfromtimestamp(int(B.t[k]))} UTC, B.mod[k] {int(B.mod[k])} "
          f"({int(B.mod[k]) // 60:02d}:{int(B.mod[k]) % 60:02d})")

with open(os.path.join(HERE, "skeptic.json"), "w", encoding="utf-8") as fh:
    json.dump(OUT, fh, indent=1, default=str)
print("wrote skeptic.json")
