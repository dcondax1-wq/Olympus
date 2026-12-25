"""Builds data.js and plans.js for "The front line" from recorded files only (READ ONLY research: nothing here trades).

    python build_data.py OF_DIR        OF_DIR = research/orderflow/real_days of branch of-days, unzipped to <day>-NQ_fp5m.csv.gz.csv

prices   data/NQ_5m.csv and data/NQ_1m.csv (the same bars the planner uses)
flow     bought / sold at each 2-point price per 5 minutes, NQ contracts. Dec 22, 23: nq/of_strip.json (day session only);
         Nov 20, 25: branch of-days (all 24 hours). Those two were recorded on the December contract, the bar file is lifted to the next one:
         the step in data/NQ_rolls.json (276.75) is added, checked against every bar, then prices are put in 2-point rows.
         No recording = null, never a guess. Night volume on Dec 22, 23 is micro contracts (data/SEAMS.md): kept apart, never mixed.
plans    nq/mockups.json for these days and the next session, unedited; the published pause (renaissance/trading_state.json)"""
import collections, csv, json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); os.chdir(ROOT)
OF = sys.argv[1]
DAYS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]
NY = "America/New_York"
def load(f):
    d = pd.read_csv(f).drop_duplicates("time").sort_values("time")
    d["w"] = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[s]").astype("int64")
    return d
five, one = load("data/NQ_5m.csv"), load("data/NQ_1m.csv")
W = lambda s: int(pd.Timestamp(s).timestamp())
seg = lambda d, a, b: d[(d.w >= a) & (d.w < b)]
news = collections.defaultdict(dict)
for r in csv.reader(open("data/news/events.csv")):
    if len(r) >= 4 and r[0] in DAYS and r[3] in ("high", "medium"): news[r[0]][(r[1], r[2])] = r[3]
for f in ("data/econ_calendar.json", "tools/web_public/nq/econ_calendar.json"):
    for e in json.load(open(f))["events"]:
        if e["date"] in DAYS and e.get("impact") in ("high", "medium"): news[e["date"]][(e["time"], e["title"])] = e["impact"]

def flow(day, a, b, m5):
    """wall time -> (volume, bought, sold, k0, [bought, sold, ...])   rows of 2 points from k0 up"""
    out = {}
    if day >= "2026-12-01":
        f = "tools/web_public/nq/of_strip.json"
        s = json.load(open(f))
        if s["day"] != day: s = json.load(open(f"research/design/chart-1225/grain/src/strip_{day}.json"))
        assert s["day"] == day
        rows = {W(f"{day} {x['t']}"): {int(c[0]): [c[1], c[2]] for c in x["cells"]} for x in s["bars"]}
        # the strip's rows are [price, bought, sold]: bought - sold must be its own delta
        for x in s["bars"]: assert abs(sum(c[1] - c[2] for c in x["cells"]) - x["d"]) <= 2, (x["t"], x["d"])
    else:
        roll = json.load(open("data/NQ_rolls.json"))["rolls"][-1]; off = roll["gap"]; assert (roll["from"], roll["to"]) == ("NQZ26", "NQH27")
        rows, diff, raw = {}, [], []
        for d in sorted({str((pd.Timestamp(day) - pd.Timedelta(days=1)).date()), day}):
            B, F = pd.read_csv(f"{OF}/{d}-NQ_bars5m.csv.gz.csv"), pd.read_csv(f"{OF}/{d}-NQ_fp5m.csv.gz.csv")
            g = dict(tuple(F.groupby("bar")))
            wt = (pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[s]").astype("int64")).tolist()
            for i, r in enumerate(B.itertuples()):
                t = wt[i]
                if not a <= t < b or t not in m5: continue
                diff.append(m5[t] - r.o); raw.append((t, r, g[i]))
        mid = float(pd.Series(diff).median()); near = sum(abs(x - off) <= 3 for x in diff) / len(diff)
        print("  contract step", off, "(data/NQ_rolls.json); measured middle", mid, f"; within 3 points on {near:.0%} of bars")
        assert abs(mid - off) <= .5 and near > .95
        for t, r, q in raw:
            c = rows[t] = {}
            for k, sold, bought in zip(q.k, q.b, q.a):
                p = int((r.l + k * .25 + off) // 2 * 2); e = c.setdefault(p, [0, 0]); e[0] += int(bought); e[1] += int(sold)
            assert sum(e[0] for e in c.values()) == r.buy and sum(e[1] for e in c.values()) == r.sell
    for t, c in rows.items():
        ks = range(min(c), max(c) + 1, 2); fl = [v for k in ks for v in c.get(k, (0, 0))]
        out[t] = [sum(fl), sum(fl[0::2]), sum(fl[1::2]), min(c), fl]
    return out

out = {}
for day in DAYS:
    d0 = pd.Timestamp(day); a, b = W(d0 - pd.Timedelta(hours=6)), W(d0 + pd.Timedelta(hours=16))
    m5, m1 = seg(five, a, b), seg(one, a, b)
    print(day, len(m5), "bars", len(m1), "minutes")
    prev = d0 - pd.Timedelta(days=1)
    while not len(seg(five, W(prev + pd.Timedelta(minutes=570)), W(prev + pd.Timedelta(hours=16)))): prev -= pd.Timedelta(days=1)
    y = seg(five, W(prev + pd.Timedelta(minutes=570)), W(prev + pd.Timedelta(hours=16)))
    fl = flow(day, a, b, dict(zip(m5.w, m5.open)))
    base = int(m5.low.min()); q = lambda v: int(round((v - base) * 4))
    out[day] = {"day": day, "name": d0.strftime("%A"), "t0": a, "base": base, "off": int(m5.time.iloc[0] - m5.w.iloc[0]),
                "bars": [[(r.w - a) // 300, q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume), *([fl[r.w][3], fl[r.w][4]] if r.w in fl else [])] for r in m5.itertuples()],
                "mins": [v for r in m1.itertuples() for v in ((r.w - a) // 60, q(r.open), q(r.high), q(r.low), q(r.close), int(r.volume))],
                "close": {"name": prev.day_name(), "px": float(y.close.iloc[-1])},
                "news": sorted([W(f"{day} {t}"), n.split(" (")[0], i] for (t, n), i in news[day].items())}
    print("  flow bars", len(fl), "news", out[day]["news"], "prev close", out[day]["close"])
doc = json.load(open("tools/web_public/nq/mockups.json")); doc["days"] = {k: v for k, v in doc["days"].items() if k in DAYS}
state = json.load(open("tools/web_public/renaissance/trading_state.json"))
put = lambda f, n, v: open(os.path.join(HERE, f), "w").write(f"/* made by build_data.py from recorded files */\nwindow.{n}=" + json.dumps(v, separators=(",", ":")) + ";\n")
print(put("data.js", "FRONT_DATA", out), put("plans.js", "FRONT_PLANS", {"doc": doc, "state": {"pause": state["pause"]}}))
