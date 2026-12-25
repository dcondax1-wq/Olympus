"""Builds data.js + plans.js for the mountain range from recorded files only. Nothing is made up.
bars    data/NQ_1m.csv one-minute bars since 18:00 ET; checked here against data/NQ_5m.csv (prices must match exactly)
cells   bought / sold NQ contracts at each 2-point price per 5 minutes: nq/of_strip.json (Dec 23) and the same file as published
        on Dec 22 (kept in ../../river/data.js). Other days have none: they stay empty, never guessed.
levels  the planner's own (nq/mockups.json), plus yesterday's close and the 9:30 open; swept = first minute that traded beyond
news    data/news/events.csv + data/econ_calendar.json
Run from anywhere: python build_data.py"""
import csv, json, os
import datetime as dt
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5))
NY = ZoneInfo("America/New_York")
DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
wall = lambda t: int(t) + int(dt.datetime.fromtimestamp(int(t), NY).utcoffset().total_seconds())
P = lambda *a: os.path.join(ROOT, *a)


def rows(f):
    out = {}
    for r in csv.DictReader(open(P("data", f))):
        t = int(r["time"])
        if t > 1796000000: out[wall(t)] = [float(r[k]) for k in ("open", "high", "low", "close", "volume")]
    return out


one, five = rows("NQ_1m.csv"), rows("NQ_5m.csv")
doc = json.load(open(P("tools/web_public/nq/mockups.json")))
strip = json.load(open(P("tools/web_public/nq/of_strip.json")))
river = open(os.path.join(HERE, "..", "..", "river", "data.js")).read()
river = json.loads(river[river.index("{"):].rstrip().rstrip(";"))["sessions"]
news = [(r["date"], r["time_et"] if "time_et" in r else r.get("time"), r.get("title") or r.get("event") or r.get("name"), r.get("impact"))
        for r in csv.DictReader(l for l in open(P("data/news/events.csv")) if not l.startswith("#"))]
news += [(e["date"], e["time"], e["title"], e["impact"]) for e in json.load(open(P("data/econ_calendar.json")))["events"]]
out = {}
for day in DAYS:
    d0 = int(dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp()); a, b = d0 - 6 * 3600, d0 + 16 * 3600
    ts = [t for t in sorted(one) if a <= t < b]
    agg = {}
    for t in ts:
        o, h, l, c, v = one[t]; g = agg.setdefault(t // 300 * 300, [o, h, l, c, 0]); g[1] = max(g[1], h); g[2] = min(g[2], l); g[3] = c; g[4] += v
    bad = [t for t in agg if t in five and agg[t][:4] != five[t][:4]]
    base = min(one[t][2] for t in ts); q = lambda x: round((x - base) * 4)
    mins = [[(t - a) // 60] + [q(x) for x in one[t][:4]] + [int(one[t][4])] for t in ts]
    cells = {}
    if strip["day"] == day:
        for x in strip["bars"]:
            hh, mm = map(int, x["t"].split(":")); cells[d0 + hh * 3600 + mm * 60] = [[int(k) for k in c] for c in x["cells"]]
    else:
        for x in river[day]["bars"]:
            if x["cells"]: cells[x["t"]] = x["cells"]
    prev = max(t for t in one if t < a and (t % 86400) == 16 * 3600 - 60)
    lv, off = [], wall(doc["days"][day]["levels"][0]["k"]) - doc["days"][day]["levels"][0]["k"]
    src = [(x["id"], x["name"], x["px"], x["k"] + off) for x in doc["days"][day]["levels"]]
    pd = dt.datetime.fromtimestamp(prev, dt.timezone.utc).strftime("%A")
    src += [("pdc", pd + "'s close", one[prev][3], a), ("open", "the 9:30 open", one[d0 + 34200][0], d0 + 34200)]
    for i, name, px, k in src:
        k = max(k, a); near = one[min(ts, key=lambda t: abs(t - k))][0]
        side = "above" if i[-1] == "h" else "below" if i[-1] == "l" else ("above" if px > near else "below")
        past = (near > px) if i[-1] == "h" else (near < px) if i[-1] == "l" else False      # price was already beyond it when it became known
        hit = None if past else next((t for t in ts if t >= k and (one[t][1] > px if side == "above" else one[t][2] < px)), None)
        lv.append({"id": i, "name": name, "px": px, "from": k, "side": side, "past": past, "taken": None if i in ("open", "pdc") else hit})
    nw = sorted({(t, n, i) for d, t, n, i in news if d == day and t})
    out[day] = {"day": day, "t0": a, "base": base, "tick": .25, "off": off, "mins": mins, "cells": {str((t - a) // 300): c for t, c in cells.items()},
                "levels": lv, "news": [[d0 + int(t[:2]) * 3600 + int(t[3:5]) * 60, n, i] for t, n, i in nw], "unit": "MNQ" if day > "2026-10-16" else "NQ"}
    print(day, len(mins), "minutes", len(agg), "bars; 5m price mismatches:", len(bad), "; cells", len(cells), "; news", nw)
doc["days"] = {k: v for k, v in doc["days"].items() if k in DAYS}
pause = json.load(open(P("tools/web_public/renaissance/trading_state.json")))["pause"]
pj = lambda x: json.dumps(x, separators=(",", ":"))
open(os.path.join(HERE, "data.js"), "w").write("// made by build_data.py from recorded bars: do not edit\nwindow.PEAKS_DATA=" + pj(out) + ";\n")
open(os.path.join(HERE, "plans.js"), "w").write("// made by build_data.py: the shared planner's file for these days, and the published pause\nwindow.PEAKS_PLANS=" + pj({"doc": doc, "state": {"pause": pause}}) + ";\n")
