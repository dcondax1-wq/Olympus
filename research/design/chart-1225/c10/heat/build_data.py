"""Builds data.js and plans.js for the heat wall from the repo's recorded files. Nothing is made up.
mins   data/NQ_1m.csv, one-minute bars (after 2026-10-16 their volume is MNQ contracts, data/SEAMS.md)
cells  bought / sold NQ contracts at each 2-point price per 5 minutes: the published strips of Dec 22 and 23 (kept in ../../grain/src)
news   data/news/events.csv + nq/econ_calendar.json
plans  tools/web_public/nq/mockups.json, unedited, only these days and the next session
Run from anywhere: python build_data.py"""
import csv, json, os
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); os.chdir(ROOT)
DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
OFF = -18000                                            # New York winter time; every day here is in it
one = pd.read_csv("data/NQ_1m.csv"); one["w"] = one.time + OFF
for d in DAYS: assert pd.Timestamp(d + " 12:00", tz="America/New_York").utcoffset().total_seconds() == OFF
W = lambda s: int(pd.Timestamp(s).timestamp())
seg = lambda a, b: one[(one.w >= a) & (one.w < b)]
news = {}
for r in csv.DictReader(open("data/news/events.csv")): news.setdefault(r["date"], []).append([r["time_et"], r["event"].split(" (")[0]])
for e in json.load(open("tools/web_public/nq/econ_calendar.json"))["events"]: news.setdefault(e["date"], []).append([e["time"], e["title"]])
out = {}
for d in DAYS:
    a = W(d) - 6 * 3600; m = seg(a, W(d) + 17 * 3600); base = int(m.low.min()); q = lambda v: int(round((v - base) * 4))
    p = pd.Timestamp(d) - pd.Timedelta(days=1)
    while not len(seg(W(f"{p.date()} 09:30"), W(f"{p.date()} 16:00"))): p -= pd.Timedelta(days=1)
    y = seg(W(f"{p.date()} 09:30"), W(f"{p.date()} 16:00"))
    cells = {}; f = f"research/design/chart-1225/grain/src/strip_{d}.json"
    if os.path.exists(f):
        s = json.load(open(f)); assert s["day"] == d
        for b in s["bars"]:
            assert b["v"] == sum(c[1] + c[2] for c in b["cells"]) and b["d"] == sum(c[1] - c[2] for c in b["cells"])
            c0 = b["cells"][0][0]; cells[W(f"{d} {b['t']}")] = [c0, [[int((c[0] - c0) / 2), c[1], c[2]] for c in b["cells"]]]
    out[d] = {"day": d, "t0": a, "base": base, "mins": [[int((r.w - a) // 60), q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume)] for r in m.itertuples()],
              "cells": cells, "yclose": float(y.close.iloc[-1]), "yname": p.day_name(), "news": news.get(d, [])}
    print(d, len(m), "minutes", len(cells), "bars with bought / sold, close before", out[d]["yclose"], y.time.iloc[-1] + OFF, out[d]["news"])
J = lambda v: json.dumps(v, separators=(",", ":"))
open(os.path.join(HERE, "data.js"), "w").write("// made by build_data.py from recorded bars\nwindow.HEAT_DATA=" + J(out) + ";\n")
doc = json.load(open("tools/web_public/nq/mockups.json")); doc["days"] = {k: v for k, v in doc["days"].items() if k in DAYS}
open(os.path.join(HERE, "plans.js"), "w").write("// made by build_data.py: the planner's own file for these days, and the published pause\nwindow.HEAT_PLANS=" + J({"doc": doc, "state": {"pause": json.load(open("tools/web_public/renaissance/trading_state.json"))["pause"]}}) + ";\n")
