"""Hub `dayplan` (team Market Brain 2026-12-02): tools/hubs/build_dayplan.py + dayplan_model.py + grade_dayplan.py.
  1. no look-ahead: features of day D built from bars cut at 01:55 / 09:25 equal the ones built from all bars; a hub built
     as of a cut is IDENTICAL when every later bar is poisoned (prices x 3); every model trains only on days before its month
  2. hub contract: id / title / asof / headline / today / stats / score / levels / src / method, <= 40 KB, no ids or emails,
     no-edge pieces are labelled "no edge" (never a call)
  3. grade(day) scores a finished day; the committed JSON parses and matches the contract
    python -X utf8 -m tests.test_hub_dayplan
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import numpy as np  # noqa: E402

import build_dayplan as B  # noqa: E402
import dayplan_model as M  # noqa: E402
import grade_dayplan as G  # noqa: E402

RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def same(a, b):
    return (np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-9


def contract(h, label):
    keys = {"id", "title", "asof", "headline", "today", "stats", "score", "src", "method"}
    check(f"{label}: contract keys", keys <= set(h), set(h))
    check(f"{label}: id", h.get("id") == "dayplan")
    s = json.dumps(h)
    check(f"{label}: <= 40 KB", len(s.encode()) <= 40_000, len(s))
    check(f"{label}: asof is ISO ET", bool(re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d-0[45]:00$", h.get("asof", ""))), h.get("asof"))
    check(f"{label}: today rows k/v/why", all({"k", "v", "why"} <= set(r) for r in h["today"]) and len(h["today"]) >= 5)
    check(f"{label}: stats rows k/v/n", all({"k", "v", "n"} <= set(r) and isinstance(r["n"], int) for r in h["stats"]))
    sc = h["score"]
    check(f"{label}: score hits/tries/what", isinstance(sc.get("hits"), int) and sc.get("tries", 0) > 500 and sc.get("what"))
    check(f"{label}: no emails / account ids", not re.search(r"@[a-z0-9-]+\.|MFFU[A-Z0-9]{4,}|\b\d{7,}\b", s), s[:200])
    check(f"{label}: levels numeric", all(isinstance(x["price"], float) for x in h.get("levels", [])))


def main():
    bars = M.load_bars()
    full = M.day_table(bars)
    # ---- 1a. feature equality at the cuts
    days = [d for d in full["day"] if d >= dt.date(2023, 1, 1)]
    pick = [days[i] for i in np.linspace(5, len(days) - 2, 5).astype(int)]
    bad = []
    for d in pick:
        for cut in ("L", "N"):
            until = B._cut_dt(d, cut).timestamp()
            part = M.day_table(bars[bars["time"] + 300 <= until].reset_index(drop=True))
            a, b = full[full["day"] == d].iloc[0], part[part["day"] == d].iloc[0]
            for c in M.FEATS[cut] + ["ratr", "pdh", "pdl", "pdc"]:
                if not same(float(a[c]), float(b[c])):
                    bad.append((d, cut, c, a[c], b[c]))
    check("no look-ahead: features at 01:55 / 09:25 equal with or without later bars (5 days x 2 cuts)", not bad, bad[:5])
    # ---- 1b. poison every bar after the cut: the hub must not change
    d = pick[-1]
    cut_t = B._cut_dt(d, "N")
    poisoned = bars.copy()
    late = poisoned["time"] + 300 > cut_t.timestamp()
    for c in ("open", "high", "low", "close"):
        poisoned.loc[late, c] = poisoned.loc[late, c] * 3
    h1 = B.build(asof=cut_t.isoformat(), bars=bars)
    h2 = B.build(asof=cut_t.isoformat(), bars=poisoned)
    check("no look-ahead: hub as of 09:25 identical when all later bars are poisoned", json.dumps(h1) == json.dumps(h2))
    check("hub as of a cut plans that day", h1["plan"]["day"] == d.isoformat() and "09:25" in h1["plan"]["cut"], h1["plan"])
    hL = B.build(asof=B._cut_dt(d, "L").isoformat(), bars=bars)
    check("hub as of 01:55 is the London plan", "01:55" in hL["plan"]["cut"] and hL["today"][0]["k"].startswith("London"), hL["plan"])
    # ---- 1c. walk-forward: training rows end before the month
    for piece in ("N_onh", "L_lon_asiah", "N_rth_range"):
        ms = dt.date(2026, 7, 1)
        tr = M._train_rows(full, piece, ms)
        check(f"walk-forward {piece}: trains only on days before {ms}", tr["day"].max() < ms and len(tr) >= M.MIN_TRAIN)
    # ---- 2. contract + honesty
    contract(h1, "hub 09:25")
    contract(hL, "hub 01:55")
    sc = M.score(M.walk_forward(full, ["N_trend", "N_onh"]))
    check("score: trend day labelled no edge, overnight high has edge (pre-registered rule)",
          not sc["N_trend"]["edge"] and sc["N_onh"]["edge"], {k: (v["edge"], v["skill_all"]) for k, v in sc.items()})
    row = [r for r in h1["today"] if r["k"] == "Trend day"]
    check("no-edge piece shown as 'no edge', not as a call", row and row[0]["v"].startswith("no edge"), row)
    # ---- 3. grade + committed JSON
    # grade the middle pick, or the next one with a finished session (even spacing can land on a half day,
    # e.g. 2024-12-24, which has no full RTH range to grade)
    g = {}
    for gd in pick[2:] + pick[:2]:
        g = G.grade(gd, bars=bars, full_days=full)
        if "error" not in g:
            break
    check("grade(day) scores both cuts", g.get("summary", {}).get("tries", 0) >= 8 and "N_onh" in g["pieces"]
          and "L_lon_asiah" in g["pieces"], g)
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "dayplan.json")
    check("committed hub json exists", os.path.exists(p))
    if os.path.exists(p):
        contract(json.load(open(p, encoding="utf-8")), "committed json")
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
