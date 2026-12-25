"""Builds data.js and plans.js for the cockpit from the repo's recorded files. Nothing is made up.
minutes  data/NQ_1m.csv (since 2026-10-16 the PC's MNQ chart: volume is MNQ contracts, see data/SEAMS.md)
flow     src/strip_<day>.json = nq/of_strip.json of that day: NQ contracts bought / sold at each 2-point price per 5 minutes
normal   the 20 recorded sessions before the day (never the day itself): the middle 1-minute range at each clock time,
         the middle range of the day so far at each clock time and of the whole day
news     data/news/events.csv ; plans: nq/mockups.json (unedited, only these days)
Run from anywhere: python build_data.py"""
import json, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5)); os.chdir(ROOT)
DAYS = ["2026-12-04", "2026-12-21", "2026-12-22", "2026-12-23"]
W = lambda s: int(pd.Timestamp(s).timestamp())
one = pd.read_csv("data/NQ_1m.csv"); one = one[one.time > 1791000000].copy()
one["w"] = pd.to_datetime(one.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[s]").astype("int64")
one["sess"] = (one.w + 6 * 3600) // 86400          # 18:00 starts the next day's session
one["m"] = ((one.w + 6 * 3600) % 86400) // 60      # minutes since 18:00
S = {k: g for k, g in one.groupby("sess")}
full = [k for k, g in S.items() if len(g) > 1150 and g.m.max() >= 1255]   # sessions recorded to 14:55 or later
news = pd.read_csv("data/news/events.csv", header=None, comment="#").values.tolist()
out = {}
for day in DAYS:
    k = W(day) // 86400; g = S[k]; prev = [q for q in full if q < k][-20:]
    base = float(g.low.min()); q4 = lambda v: int(round((v - base) * 4))
    mins = [[int(r.m), q4(r.open), q4(r.high), q4(r.low), q4(r.close), int(r.volume)] for r in g.itertuples()]
    rng = np.full((20, 1380), np.nan); sofar = np.full((20, 1380), np.nan); vol = np.full((20, 1380), np.nan)
    for i, q in enumerate(prev):
        p = S[q]; p = p[p.m < 1380]; a = p.m.values
        rng[i, a] = (p.high - p.low).values; vol[i, a] = p.volume.values
        s = pd.Series((p.high.cummax() - p.low.cummin()).values, index=a).reindex(range(1380)).ffill().values; sofar[i] = s
    import warnings; warnings.simplefilter("ignore")
    slot = lambda A, i: np.nanmedian(A[:, max(0, i * 5 - 5):i * 5 + 10])
    normal = {"n": len(prev), "from": str(pd.Timestamp(prev[0] * 86400, unit="s").date()), "to": str(pd.Timestamp(prev[-1] * 86400, unit="s").date()),
              "min": [round(float(slot(rng, i)), 2) for i in range(276)], "sofar": [round(float(np.nanmedian(sofar[:, i * 5 + 4])), 2) for i in range(276)],
              "day": float(np.nanmedian(sofar[:, 1259])), "vol": [int(slot(vol, i) * 5) for i in range(276)]}
    y = S[prev[-1]]; yr = y[(y.m >= 930) & (y.m < 1320)]
    pday = pd.Timestamp(prev[-1] * 86400, unit="s").day_name()
    flow = {}
    f = f"{HERE}/src/strip_{day}.json"
    if os.path.exists(f):
        for x in json.load(open(f))["bars"]:
            flow[W(f"{day} {x['t']}")] = {"d": x["d"], "c": [[int(c[0]), c[1], c[2]] for c in x["cells"]]}
    ev = [[W(f"{day} {r[1]}"), r[2].split(" (")[0]] for r in news if str(r[0]) == day]
    out[day] = {"day": day, "t0": W(day) - 6 * 3600, "base": base, "mins": mins, "tick": .25, "yclose": float(yr.close.iloc[-1]), "prev": pday, "flow": flow,
                "news": ev, "normal": normal, "unit": "MNQ"}
    print(day, len(mins), "min, last m", g.m.max(), "range", g.high.max() - g.low.min(), "normal day", normal["day"], "yclose", out[day]["yclose"], pday, len(flow), "flow bars", ev, normal["from"], normal["to"], len(prev))
open(f"{HERE}/data.js", "w").write("// made by build_data.py from recorded bars\nwindow.COCKPIT_DATA=" + json.dumps(out, separators=(",", ":")) + ";\n")
doc = json.load(open("tools/web_public/nq/mockups.json")); doc["days"] = {d: doc["days"][d] for d in DAYS}
pause = json.load(open("tools/web_public/renaissance/trading_state.json"))["pause"]
open(f"{HERE}/plans.js", "w").write("// made by build_data.py: ATLAS's mock-ups for these days and the next session, and the published pause\nwindow.COCKPIT_PLANS=" + json.dumps({"doc": doc, "state": {"pause": pause}}, separators=(",", ":")) + ";\n")
print({f: os.path.getsize(f"{HERE}/{f}") for f in ("data.js", "plans.js")})
