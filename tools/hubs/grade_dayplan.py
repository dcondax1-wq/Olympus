"""Grade the `dayplan` hub's forecasts for a past day (team Market Brain 2026-12-02). Read-only.

    python -X utf8 tools/hubs/grade_dayplan.py                      grade the latest finished day
    python -X utf8 tools/hubs/grade_dayplan.py --day 2026-11-25     one day
    python -X utf8 tools/hubs/grade_dayplan.py --day 2026-11-25 --log research/dayplan/grades.jsonl   append one JSON line
    from grade_dayplan import grade;  g = grade("2026-11-25")

The forecasts are rebuilt exactly as the hub would have made them: bars cut at 01:55 / 09:25 ET of that day, models fit on
days before its month. The outcome comes from the finished day. Per piece: forecast, outcome, loss vs the naive baseline,
hit (yes/no: called side right; range: inside p25-p75).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dayplan_model as M  # noqa: E402
from build_dayplan import _cut_dt, forecast_day  # noqa: E402


def _pinball(y, q):
    return sum(max(a * (y - x), (a - 1) * (y - x)) for a, x in zip(M.QS, q)) / len(M.QS)


def grade(day, bars=None, full_days=None, edge=None) -> dict:
    """{day, pieces: {piece: {...}}, summary}. bars = the full 5m frame (default data/NQ_5m.csv)."""
    if isinstance(day, str):
        day = dt.date.fromisoformat(day)
    if bars is None:
        bars = M.load_bars()
    full = full_days if full_days is not None else M.day_table(bars)
    row = full[full["day"] == day]
    if row.empty or not np.isfinite(row["y_rth_rng"].iloc[0]):
        return {"day": day.isoformat(), "error": "day not finished or not in the data"}
    out = {}
    for cut in ("L", "N"):
        until = _cut_dt(day, cut).timestamp()
        part = bars[bars["time"] + M.BAR * 60 <= until].reset_index(drop=True)
        fc = forecast_day(M.day_table(part), day, cut)
        for piece, f in fc.items():
            _, kind, ycol, _, name = M.PIECES[piece]
            y = row[ycol].iloc[0]
            g = {"name": name, "edge": bool(edge.get(piece, False)) if edge else None}
            if "skip" in f or not np.isfinite(y):
                g["skip"] = f.get("skip", "no outcome")
            elif kind == "bin":
                g.update(p=round(f["p"], 4), base=round(f["base"], 4), y=int(y),
                         brier=round((f["p"] - y) ** 2, 4), brier_base=round((f["base"] - y) ** 2, 4),
                         hit=bool((f["p"] >= 0.5) == (y == 1)))
            elif kind == "range":
                q = f["q"]
                g.update(q=[round(x, 1) for x in q], y=round(float(y), 2), hit=bool(q[0] <= y <= q[2]),
                         pinball=round(_pinball(y, q), 2), pinball_base=round(_pinball(y, f["clim"]), 2))
            else:
                yi = int(y)
                g.update(p=[round(x, 3) for x in f["p"]], y=M.TIME_BUCKETS[yi][0],
                         logloss=round(-math.log(max(f["p"][yi], 1e-6)), 4),
                         logloss_base=round(-math.log(max(f["base"][yi], 1e-6)), 4))
            out[piece] = g
    scored = [g for g in out.values() if "hit" in g]
    better = [g for g in out.values() if "brier" in g and g["brier"] < g["brier_base"]]
    nb = [g for g in out.values() if "brier" in g]
    return {"day": day.isoformat(), "pieces": out,
            "summary": {"hits": sum(g["hit"] for g in scored), "tries": len(scored),
                        "beat_base": f"{len(better)}/{len(nb)} yes/no pieces had a lower Brier than the base rate"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    ap.add_argument("--log", default=None)
    a = ap.parse_args()
    bars = M.load_bars()
    full = M.day_table(bars)
    if a.day is None:
        done = full[full["y_rth_rng"].notna()]
        a.day = done["day"].iloc[-1].isoformat()
    edge = {}
    sp = os.path.join(M.ROOT, "research", "dayplan", "score.json")
    if os.path.exists(sp):
        edge = {k: v.get("edge", False) for k, v in json.load(open(sp, encoding="utf-8")).items()}
    g = grade(a.day, bars=bars, full_days=full, edge=edge)
    s = json.dumps(g, ensure_ascii=False)
    if a.log:
        os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
        with open(a.log, "a", encoding="utf-8") as fh:
            fh.write(s + "\n")
    print(json.dumps(g, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
