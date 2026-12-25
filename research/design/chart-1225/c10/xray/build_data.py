"""The X-ray: builds data.js. Run from the repo root:  python research/design/chart-1225/c10/xray/build_data.py
Nothing is invented. Sources:
  data/NQ_5m.csv, data/NQ_1m.csv      open / high / low / close / volume (the 1-minute bars are what a bar shows inside where bought / sold was not recorded)
  src/strip_<day>.json                nq/of_strip.json of that day: contracts bought / sold in each 2-point price step, 9:30 to 15:15 ET
  nq/mockups.json, trading_state.json ATLAS's plans, levels and record, read in the page by planner_core.js (copied unchanged)
  nq/of_days.json                     bought minus sold of the whole day
  data/news/events.csv, data/econ_calendar.json, nq/econ_calendar.json   the news times
"""
import csv, datetime as dt, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../../../../..")); R = lambda p: os.path.join(ROOT, p)
DAYS = ["2026-12-23", "2026-12-22", "2026-12-21", "2026-12-08", "2026-12-04"]; OFF = -18000            # December: New York = UTC - 5 h
def rows(p, lo): return [r for r in ([int(x[0]), *map(float, x[1:5]), int(float(x[5]))] for x in list(csv.reader(open(R(p))))[1:]) if r[0] >= lo]
q = lambda x: round(x * 4)                                                                           # prices travel as whole ticks
lo = 1796000000; m5, m1 = rows("data/NQ_5m.csv", lo), rows("data/NQ_1m.csv", lo)
news = {}
for r in csv.DictReader(open(R("data/news/events.csv"))): news.setdefault(r["date"], {})[r["time_et"]] = [r["event"], r["impact"]]
for p in ("data/econ_calendar.json", "tools/web_public/nq/econ_calendar.json"):
    for e in json.load(open(R(p)))["events"]:
        if e.get("time") and e.get("impact") in ("high", "medium"): news.setdefault(e["date"], {}).setdefault(e["time"], [e["title"], e["impact"]])
ofd = {r[0]: r for r in json.load(open(R("tools/web_public/nq/of_days.json")))["days"]}
out = {}
for day in DAYS:
    noon = int(dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp()) - OFF; t0, t1 = noon - 6 * 3600, noon + 17 * 3600
    B = [r for r in m5 if t0 <= r[0] < t1]; M = [r for r in m1 if t0 <= r[0] < t1]; cells = {}; diff = far = 0
    p = os.path.join(HERE, "src", f"strip_{day}.json")
    if os.path.exists(p):
        for b in json.load(open(p))["bars"]:
            h, m = map(int, b["t"].split(":")); t = noon + h * 3600 + m * 60; k = next(r for r in B if r[0] == t)
            assert sum(c[1] + c[2] for c in b["cells"]) == b["v"]
            cells[t] = [[int(c[0] / 2), c[1], c[2]] for c in b["cells"]]
            diff += [b["o"], b["h"], b["l"], b["c"]] != k[1:5]; far = max(far, *(abs(x - y) for x, y in zip([b["o"], b["h"], b["l"], b["c"]], k[1:5])))
    out[day] = {"t0": t0, "off": OFF, "bars": [[(r[0] - t0) // 300, *map(q, r[1:5]), r[5]] for r in B], "ones": [[(r[0] - t0) // 60, *map(q, r[1:5]), r[5]] for r in M],
                "cells": {(t - t0) // 300: [c[0][0], [x for z in c for x in z[1:]]] if all(b[0] - a[0] == 1 for a, b in zip(c, c[1:])) else c for t, c in cells.items()},
                "news": [[k, *v] for k, v in sorted(news.get(day, {}).items())], "total": ofd.get(day, [None] * 6)[1:3]}
    print(day, len(B), "bars", len(M), "minutes", len(cells), "with bought / sold;", diff, "candles differ between the two recorders, by at most", far, "points", out[day]["news"], out[day]["total"])
mk = json.load(open(R("tools/web_public/nq/mockups.json"))); mk["days"] = {d: mk["days"][d] for d in DAYS if d in mk["days"]}
st = json.load(open(R("tools/web_public/renaissance/trading_state.json")))
js = "/* Built by build_data.py from recorded sessions. Do not edit. */\n(typeof window!=='undefined'?window:globalThis).XRAY_DATA=" + json.dumps({"days": out, "plans": mk, "state": {"pause": st.get("pause")}}, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "data.js"), "w").write(js); print(len(js) // 1024, "KB")
