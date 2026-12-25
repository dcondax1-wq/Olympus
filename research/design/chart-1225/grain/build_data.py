"""The grain: builds data.js for the two recorded sessions this look replays. Run from the repo root:
    python research/design/chart-1225/grain/build_data.py
Sources (nothing invented):
  src/strip_<day>.json   nq/of_strip.json of that day: 5-minute bars, contracts bought / sold per 2-point price step
  data/NQ_1m.csv         the 1-minute path, only used to move the price inside a 5-minute bar
  src/mockups.json       the plan lane's nq/mockups.json (branch night-1225-chart-plan, 6eb5399a), cut here to these two sessions;
                         planner_core.js is that lane's file, copied unchanged
"""
import datetime as dt, json, os
from zoneinfo import ZoneInfo
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
ET = ZoneInfo("America/New_York"); DAYS = ["2026-12-22", "2026-12-23"]
m1 = pd.read_csv(os.path.join(ROOT, "data/NQ_1m.csv"))
wall = lambda t: int(t) + int(dt.datetime.fromtimestamp(int(t), ET).utcoffset().total_seconds())   # New York wall time as unix s
days = {}
for day in DAYS:
    st = json.load(open(os.path.join(HERE, "src", f"strip_{day}.json"))); base = int(dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp())
    bars = []
    for b in st["bars"]:
        h, m = map(int, b["t"].split(":")); t = base + h * 3600 + m * 60
        bars.append({"t": t, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "d": b["d"], "cells": b["cells"]})
    t0, t1 = bars[0]["t"], bars[-1]["t"] + 300
    mm = [[wall(r.time), r.open, r.high, r.low, r.close, int(r.volume)] for r in m1.itertuples() if t0 <= wall(r.time) < t1]
    days[day] = {"day": day, "tick": st["tick"], "bucket": st["bucket"], "bars": bars, "min": mm, "utc": base + 43200 - wall(base + 43200)}
    print(day, len(bars), len(mm), "contracts", sum(b["v"] for b in bars), "utc minus wall", days[day]["utc"])
    for b in bars: assert sum(c[1] + c[2] for c in b["cells"]) == b["v"], b["t"]
plan = json.load(open(os.path.join(HERE, "src", "mockups.json"))); plan["days"] = {d: plan["days"][d] for d in DAYS}; plan["next"] = None
js = "/* Built by build_data.py from recorded sessions. Do not edit. */\n(typeof window!=='undefined'?window:globalThis).GRAIN_DATA=" + json.dumps({"days": days, "plan": plan}, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "data.js"), "w").write(js); print(len(js))
