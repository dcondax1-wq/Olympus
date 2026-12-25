"""Builds data.js and plans.js for the tower from the repo's recorded files. Nothing is made up.
mins   data/NQ_1m.csv, checked against data/NQ_5m.csv (after 2026-10-16 the file is the PC's MNQ chart: volume = MNQ contracts, data/SEAMS.md)
cells  bought / sold NQ contracts at each 2-point price per 5 minutes: nq/of_strip.json (Dec 23) and the same file of the evening before,
       kept in ../../river/data.js (Dec 22). No record = no numbers, never guessed.
news   data/news/events.csv + data/econ_calendar.json;  plans: nq/mockups.json, only these days
Run from anywhere: python build_data.py"""
import csv, json, os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); R = lambda *p: os.path.join(ROOT, *p)
NY = ZoneInfo("America/New_York"); DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
unix = lambda day, hm: int(datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=NY).timestamp())
rows = lambda f: [(int(r[0]), *map(float, r[1:5]), int(float(r[5]))) for r in list(csv.reader(open(R("data", f))))[1:] if int(r[0]) > 1795900000]
one, five = rows("NQ_1m.csv"), {r[0]: r for r in rows("NQ_5m.csv")}
strip = json.load(open(R("tools/web_public/nq/of_strip.json")))
cells = {strip["day"]: {unix(strip["day"], b["t"]): b["cells"] for b in strip["bars"]}}
s = open(R("research/design/chart-1225/river/data.js")).read(); riv = json.JSONDecoder().raw_decode(s[s.index("{", s.index("RIVER_DATA")):])[0]
cells["2026-12-22"] = {b["t"]: b["cells"] for b in riv["sessions"]["2026-12-22"]["bars"] if b.get("cells")}
news = {}
for r in csv.reader(open(R("data/news/events.csv"))):
    news.setdefault(r[0], []).append([r[1], r[2].split(" (")[0].split(" + ")[0]])
for e in json.load(open(R("data/econ_calendar.json")))["events"]:
    if not any(x[0] == e["time"] for x in news.get(e["date"], [])): news.setdefault(e["date"], []).append([e["time"], e["title"]])
NAME = {'Non-Farm Payrolls': 'Jobs report', 'Prelim UoM Consumer Sentiment': 'Consumer mood'}
news = {d: [[h, NAME.get(w, w)] for h, w in v] for d, v in news.items()}
out = {}
for day in DAYS:
    d0 = datetime.fromtimestamp(unix(day, "12:00") - 86400, NY).date().isoformat(); a, b = unix(d0, "18:00"), unix(day, "17:00")
    m = [r for r in one if a <= r[0] < b]; base = min(r[3] for r in m); q = lambda v: round((v - base) * 4)
    bad = 0; g = {}
    for r in m:
        x = g.setdefault(r[0] // 300 * 300, [r[1], r[2], r[3], r[4]]); x[1] = max(x[1], r[2]); x[2] = min(x[2], r[3]); x[3] = r[4]
    for t, x in g.items():
        f = five.get(t); bad += f is None or tuple(x) != f[1:5]
    prev = [r for r in one if r[0] < a and unix(datetime.fromtimestamp(r[0], NY).date().isoformat(), "09:30") <= r[0] < unix(datetime.fromtimestamp(r[0], NY).date().isoformat(), "16:00")]
    last = prev[-1]; pname = datetime.fromtimestamp(last[0], NY).strftime("%A")
    c = cells.get(day, {})
    out[day] = dict(day=day, t0=a, base=base, mins=[[(r[0] - a) // 60, q(r[1]), q(r[2]), q(r[3]), q(r[4]), r[5]] for r in m],
                    prevClose=[f"{pname}'s close", last[4]], prevCloseAt=datetime.fromtimestamp(last[0] + 60, NY).strftime("%H:%M"),
                    cells={str(t): [v[0][0], [w for z in v for w in (round((z[0] - v[0][0]) / 2), z[1], z[2])]] for t, v in c.items()},
                    news=[[unix(day, h), w] for h, w in sorted(news.get(day, []))])
    print(day, len(m), "minutes", len(g), "bars, mismatches with the 5m file:", bad, "cells", len(c), out[day]["prevClose"], out[day]["prevCloseAt"], out[day]["news"])
J = lambda o: json.dumps(o, separators=(",", ":"))
open(os.path.join(HERE, "data.js"), "w").write("/* recorded sessions, made by build_data.py */\nwindow.TOWER_DATA=" + J(out) + ";\n")
doc = json.load(open(R("tools/web_public/nq/mockups.json"))); doc["days"] = {k: doc["days"][k] for k in DAYS}
doc["next"].pop("ctx", None)
state = json.load(open(R("tools/web_public/renaissance/trading_state.json")))
open(os.path.join(HERE, "plans.js"), "w").write("/* the planner's own mock-ups (nq/mockups.json) and the published pause */\nwindow.TOWER_PLANS=" + J({"doc": doc, "state": {"pause": state["pause"]}}) + ";\n")
