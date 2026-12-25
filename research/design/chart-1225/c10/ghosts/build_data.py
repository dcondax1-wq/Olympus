"""Recorded sessions for the ghost chart (read only).   python -X utf8 research/design/chart-1225/c10/ghosts/build_data.py
days.js: one-minute bars (data/NQ_1m.csv; after 2026-10-16 MNQ contracts), bought / sold at each 2-point price where it was recorded
(nq/of_strip.json, NQ contracts; Dec 22 = the same file as published that evening, kept in ../../river/data.js), yesterday's close, news.
plans.js: nq/mockups.json cut to these days + the published pause. planner_core.js: an unedited copy."""
import csv, json, os, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); NQ = os.path.join(ROOT, "tools/web_public/nq")
from ghosts import DAYS
P = lambda *a: os.path.join(ROOT, *a)
one = pd.read_csv(P("data/NQ_1m.csv"))
w = pd.to_datetime(one.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
s = w + pd.Timedelta(hours=6)
one["day"], one["m"] = s.dt.strftime("%Y-%m-%d"), s.dt.hour * 60 + s.dt.minute       # minutes since 6 PM
r = open(P("research/design/chart-1225/river/data.js")).read(); river = json.loads(r[r.index("{"):r.rindex("}") + 1])["sessions"]
strip = json.load(open(os.path.join(NQ, "of_strip.json")))
ev = {}
for f in ("events.csv", "ff_archive.csv"):
    for x in csv.DictReader(open(P("data/news", f))):
        ev.setdefault(x["date"], []).append([x["time_et"], x["event"]])
for x in json.load(open(os.path.join(NQ, "econ_calendar.json")))["events"]:
    ev.setdefault(x["date"], []).append([x["time"], x["title"]])
out, names = {}, sorted(one.day.unique())
for d in DAYS:
    g = one[one.day == d]; base = int(g.low.min()); q = lambda v: round((v - base) * 4)
    prev = [n for n in names if n < d and len(one[(one.day == n) & (one.m >= 1300)])][-1]; y = one[one.day == prev]
    flow = {}
    if d == strip["day"]:
        for b in strip["bars"]:
            h, m = map(int, b["t"].split(":")); flow[((h + 6) * 60 + m) // 5] = b["cells"]
    elif d in river:
        for b in river[d]["bars"]:
            if b.get("cells"):
                m = pd.Timestamp(b["t"], unit="s") + pd.Timedelta(hours=6); flow[(m.hour * 60 + m.minute) // 5] = b["cells"]
    out[d] = dict(base=base, t0=int(g.time.iloc[0]) - int(g.m.iloc[0]) * 60, pclose=float(y[y.m < 1320].close.iloc[-1]), prev=pd.Timestamp(prev).day_name(), news=ev.get(d, []),
                  unit="MNQ" if d > "2026-10-16" else "NQ", mins=[[int(x.m), q(x.open), q(x.high), q(x.low), q(x.close), int(x.volume)] for x in g.itertuples()], flow=flow)
    print(d, len(g), "minutes", len(flow), "bars with bought / sold", out[d]["prev"], out[d]["pclose"], out[d]["news"])
W = lambda f, v, x: open(os.path.join(HERE, f), "w").write(f"/* made by build_data.py */\nwindow.{v}=" + json.dumps(x, separators=(",", ":")) + ";\n")
W("days.js", "GHOST_DAYS", dict(order=DAYS, days=out))
doc = json.load(open(os.path.join(NQ, "mockups.json"))); doc["days"] = {k: v for k, v in doc["days"].items() if k in out}
W("plans.js", "GHOST_PLANS", dict(doc=doc, state=dict(pause=json.load(open(P("tools/web_public/renaissance/trading_state.json")))["pause"])))
shutil.copy(os.path.join(NQ, "planner_core.js"), HERE)
