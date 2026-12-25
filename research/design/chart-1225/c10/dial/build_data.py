"""Builds data.js and plans.js for the day dial from the repo's recorded files. Nothing is made up.
mins    data/NQ_1m.csv, one-minute bars from 6 PM to 5 PM New York (after 2026-10-16: the PC's MNQ chart, volume = MNQ contracts, data/SEAMS.md)
cells   bought / sold at each 2-point price per 5 minutes (NQ contracts): nq/of_strip.json for its day, the saved strip of Dec 22
levels  yesterday's 9:30-4:00 close and today's 9:30 open; every other level comes from the planner's file at run time
news    data/news/events.csv, nq/econ_calendar.json, data/news/ff_thisweek.json (US events with a time)
plans   nq/mockups.json (these days, the next session) and the published pause
Run from anywhere: python build_data.py"""
import csv, datetime as dt, json, os
from zoneinfo import ZoneInfo
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); os.chdir(ROOT)
NY = ZoneInfo("America/New_York"); DAYS = ["2026-12-23", "2026-12-22", "2026-12-08", "2026-12-04"]
J = lambda p: json.load(open(p, encoding="utf-8"))
one = pd.read_csv("data/NQ_1m.csv"); one = one[one.time > 1795000000].copy()
one["w"] = [int(t) + int(dt.datetime.fromtimestamp(int(t), NY).utcoffset().total_seconds()) for t in one.time]
five = pd.read_csv("data/NQ_5m.csv"); five = five[five.time > 1795000000]; five = {int(r.time): r for r in five.itertuples()}
W = lambda day, hm: int(pd.Timestamp(f"{day} {hm}").timestamp())
seg = lambda a, b: one[(one.w >= a) & (one.w < b)]
strips = {}
for p in ("research/design/chart-1225/grain/src/strip_2026-12-22.json", "tools/web_public/nq/of_strip.json"):
    s = J(p); strips[s["day"]] = s


def news(day):
    out = {}
    for r in csv.DictReader(open("data/news/events.csv", encoding="utf-8")):
        if r["date"] == day: out[r["time_et"]] = (r["event"], r["impact"])
    for e in J("tools/web_public/nq/econ_calendar.json")["events"]:
        if e["date"] == day and e["time"] not in out: out[e["time"]] = (e["title"], e["impact"])
    ff = J("data/news/ff_thisweek.json"); ff = ff if isinstance(ff, list) else ff.get("events", [])
    for e in ff:
        if e.get("country") == "USD" and str(e.get("date", ""))[:10] == day and e.get("impact") in ("High", "Medium"):
            t = dt.datetime.fromisoformat(e["date"]).astimezone(NY).strftime("%H:%M")
            if t not in out: out[t] = (e["title"], e["impact"].lower())
    return [{"t": W(day, k), "name": v[0], "impact": v[1]} for k, v in sorted(out.items())]


def build(day):
    d0 = pd.Timestamp(day); prev = d0 - pd.Timedelta(days=1)
    a, b = W((d0 - pd.Timedelta(days=1)).date(), "18:00"), W(day, "17:00")
    while not len(seg(W(prev.date(), "09:30"), W(prev.date(), "16:00"))): prev -= pd.Timedelta(days=1)
    m, y = seg(a, b), seg(W(prev.date(), "09:30"), W(prev.date(), "16:00"))
    bad = 0
    for t, g in m.groupby(m.time // 300 * 300):
        r = five.get(int(t))
        if r is None or (g.open.iloc[0], g.high.max(), g.low.min(), g.close.iloc[-1]) != (r.open, r.high, r.low, r.close): bad += 1
    base = float(m.low.min()); q = lambda v: int(round((v - base) * 4))
    o = m[m.w >= W(day, "09:30")]
    flow = {}
    if day in strips:
        for x in strips[day]["bars"]: flow[W(day, x["t"])] = {"v": x["v"], "d": x["d"], "cells": [[c[0], c[1], c[2]] for c in x["cells"]]}
    n = news(day)
    print(day, len(m), "minutes, last", m.w.iloc[-1] - a, "s; bars unlike the 5-minute file:", bad, "; flow bars", len(flow), "; news", [(x["name"], x["t"]) for x in n])
    return {"day": day, "name": d0.strftime("%A"), "prev": prev.strftime("%A"), "t0": a, "t1": b, "base": base,
            "mins": [[int((r.w - a) // 60), q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume)] for r in m.itertuples()],
            "close": float(y.close.iloc[-1]), "open": float(o.open.iloc[0]), "flow": flow, "news": n}


def put(name, var, x, note):
    with open(os.path.join(HERE, name), "w") as f: f.write(f"// {note}\nwindow.{var}=" + json.dumps(x, separators=(",", ":")) + ";\n")


put("data.js", "DIAL_DATA", [build(d) for d in DAYS], "made by build_data.py from recorded bars")
doc = J("tools/web_public/nq/mockups.json"); doc["days"] = {k: v for k, v in doc["days"].items() if k in DAYS}
put("plans.js", "DIAL_PLANS", {"doc": doc, "state": {"pause": J("tools/web_public/renaissance/trading_state.json")["pause"]}}, "made by build_data.py: the planner's own file for these days")
