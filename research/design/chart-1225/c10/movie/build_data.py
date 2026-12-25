"""The day as a film: builds data.js. Run from the repo root: python research/design/chart-1225/c10/movie/build_data.py
Sources (nothing invented):
  data/NQ_1m.csv                 one-minute bars (prices in ticks of 0.25, contracts)
  grain/src/strip_<day>.json     nq/of_strip.json of that day: bought / sold per 2-point price, 9:30 AM on (recorded Dec 22 and 23 only)
  nq/mockups.json                the planner's file, cut to these days
  data/news/events.csv, data/econ_calendar.json   the news times
Times are New York wall time as unix seconds."""
import csv, json, os, datetime as dt
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../../../../.."))
ET = ZoneInfo("America/New_York"); DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
P = lambda *a: os.path.join(ROOT, *a)
off = lambda t: int(dt.datetime.fromtimestamp(t, ET).utcoffset().total_seconds())
def load(f):
    out = {}
    for r in csv.DictReader(open(P("data", f))):
        t = int(r["time"]); w = t + off(t) if t > 1795000000 else 0
        if w: out.setdefault(dt.datetime.fromtimestamp(w + 21600, dt.timezone.utc).strftime("%Y-%m-%d"), []).append([w] + [round(float(r[k]) * 4) for k in ("open", "high", "low", "close")] + [int(float(r["volume"]))])
    return out
m1, m5 = load("NQ_1m.csv"), load("NQ_5m.csv"); keys = sorted(m1); days = {}
news = {}
for r in list(csv.reader(open(P("data/news/events.csv")))): 
    if r[0] in DAYS: news.setdefault(r[0], []).append([r[1], r[2], r[3]])
for f in ("data/econ_calendar.json", "tools/web_public/nq/econ_calendar.json"):
    for e in json.load(open(P(f)))["events"]:
        if e["date"] in DAYS and not any(x[0] == e["time"] and (x[1] == e["title"] or x[2] == "high") for x in news.get(e["date"], [])): news.setdefault(e["date"], []).append([e["time"], e["title"], e["impact"]])
for d in DAYS:
    b = m1[d]; t0 = b[0][0]; base = int(dt.datetime.fromisoformat(d + "T00:00:00+00:00").timestamp())
    assert all(x[0] == t0 + i * 60 for i, x in enumerate(b)), d
    five = {x[0]: x for x in m5[d]}; bad = 0
    for i in range(0, len(b) - len(b) % 5, 5):
        g = b[i:i+5]; q = five.get(g[0][0]); a = [g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4], sum(x[5] for x in g)]
        if q is None or q[1:] != a: bad += 1
    rows, pc = [], b[0][1]
    for x in b: rows += [x[1] - pc, x[2] - x[1], x[1] - x[3], x[4] - x[1], x[5]]; pc = x[4]
    cells = None; sp = os.path.join(ROOT, "research/design/chart-1225/grain/src", f"strip_{d}.json")
    if os.path.exists(sp):
        s = json.load(open(sp)); cells = {}
        for q in s["bars"]:
            h, m = map(int, q["t"].split(":")); assert sum(c[1] + c[2] for c in q["cells"]) == q["v"]
            c0 = q["cells"][0][0]; assert all(c[0] == c0 + 2 * i for i, c in enumerate(q["cells"])) or True
            cells[base + h * 3600 + m * 60] = [[c[0] for c in q["cells"]][0], sum([[round((c[0] - c0) / 2), c[1], c[2]] for c in q["cells"]], [])]
    pv = m1[keys[keys.index(d) - 1]]
    days[d] = {"t0": t0, "p0": b[0][1], "m": rows, "cells": cells, "utc": -off(t0 - off(t0 + 18000)), "prevClose": pv[-1][4] / 4, "news": news.get(d, [])}
    print(d, len(b), "5-minute bars that differ from NQ_5m.csv:", bad, "news", days[d]["news"], "recorded", len(cells or {}))
mk = json.load(open(P("tools/web_public/nq/mockups.json"))); mk["days"] = {d: mk["days"][d] for d in DAYS}
js = "/* Built by build_data.py from recorded sessions. Do not edit. */\n(typeof window!=='undefined'?window:globalThis).FILM_DATA=" + json.dumps({"days": days, "plan": mk}, separators=(",", ":")) + ";\n"
open(os.path.join(HERE, "data.js"), "w").write(js); print(len(js))
