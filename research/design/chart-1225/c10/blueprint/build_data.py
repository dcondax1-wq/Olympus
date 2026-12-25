"""Builds data.js for the blueprint chart from the repo's recorded files. Nothing is made up.  python build_data.py  (about 10 s)
mins   data/NQ_1m.csv, checked against data/NQ_5m.csv. After 2026-10-16 this is the PC's MNQ chart: volume = micro contracts (data/SEAMS.md)
flow   chart-1225/grain/src/strip_<day>.json (nq/of_strip.json as recorded that day): NQ contracts bought / sold at each 2-point price, from 9:30 AM.
       Days without a strip have no bought / sold numbers: the page says so, never a guess.
news   data/news/events.csv + data/econ_calendar.json, only what the files name for that day
plan   tools/web_public/nq/mockups.json (planner), cut to these days; planner_core.js is copied unchanged"""
import csv, json, os, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); NY = "America/New_York"
R = lambda *p: os.path.join(ROOT, *p)
DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
def load(f):
    d = pd.read_csv(R("data", f)); d = d[d.time >= 1795500000].copy()
    d["w"] = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[s]").astype("int64"); return d
one, five = load("NQ_1m.csv"), load("NQ_5m.csv")
W = lambda s: int(pd.Timestamp(s).timestamp())
ev = {}
for r in csv.reader(open(R("data/news/events.csv"))):
    if r and r[0] in DAYS: ev.setdefault(r[0], {})[(r[1], r[2])] = r[3]
for e in json.load(open(R("data/econ_calendar.json")))["events"] + json.load(open(R("tools/web_public/nq/econ_calendar.json")))["events"]:
    if e["date"] in DAYS: ev.setdefault(e["date"], {})[(e["time"], e["title"])] = e["impact"]
out = {}
for day in DAYS:
    d0 = pd.Timestamp(day); a = W(f"{(d0 - pd.Timedelta(days=1)).date()} 18:00"); m = one[(one.w >= a) & (one.w < W(f"{day} 17:00"))]
    g = m.groupby(m.w // 300 * 300).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
    j = g.join(five.set_index("w")[["open", "high", "low", "close"]], rsuffix="5", how="inner")
    bad = int(sum(((j[k] - j[k + "5"]).abs() > 1e-9).sum() for k in ("open", "high", "low", "close")))
    base = int(m.low.min()); q = lambda v: int(round((v - base) * 4))
    y = one[one.w < W(f"{(d0 - pd.Timedelta(days=1)).date()} 16:00")] if d0.dayofweek else one[one.w < W(f"{(d0 - pd.Timedelta(days=3)).date()} 16:00")]
    yl = y.iloc[-1]; flow = {}; f = os.path.join(HERE, f"../../grain/src/strip_{day}.json")
    if os.path.exists(f):
        for b in json.load(open(f))["bars"]: flow[str(W(f"{day} {b['t']}"))] = [b["d"], [x for c in b["cells"] for x in (int(c[0]), c[1], c[2])]]
    out[day] = dict(day=day, t0=a, off=int(m.w.iloc[0] - m.time.iloc[0]), base=base, name=d0.day_name(), yclose=[f"{pd.Timestamp(yl.w, unit='s').day_name()}'s 4 PM close", float(yl.close)],
        mins=[[int((r.w - a) // 60), q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume)] for r in m.itertuples()], flow=flow,
        news=[dict(t=W(f"{day} {k[0]}"), title=k[1], impact=v) for k, v in sorted(ev.get(day, {}).items())])
    print(day, len(m), "minutes", len(g), "bars, mismatches with the 5m file:", bad, "flow bars", len(flow), out[day]["yclose"], pd.Timestamp(yl.w, unit="s"), out[day]["news"])
doc = json.load(open(R("tools/web_public/nq/mockups.json"))); doc["days"] = {k: v for k, v in doc["days"].items() if k in out}
state = json.load(open(R("tools/web_public/renaissance/trading_state.json")))
with open(os.path.join(HERE, "data.js"), "w") as fh:
    fh.write("// made by build_data.py from recorded bars and ATLAS's own rules\n(typeof window!=='undefined'?window:globalThis).BP_DATA=" + json.dumps(dict(order=DAYS, days=out, plan=doc, state={"pause": state["pause"]}), separators=(",", ":")) + ";\n")
shutil.copy(R("tools/web_public/nq/planner_core.js"), HERE); print(os.path.getsize(os.path.join(HERE, "data.js")))
