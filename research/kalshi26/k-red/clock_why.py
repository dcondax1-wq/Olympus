"""Attack 5: who pays, and is it fading? The move itself (hundredths of a percent, from Kalshi's own start and settle prices), window by window, in three stretches:
A = while Kalshi still listed the 17:00 to 18:15 ET windows (Aug 3 - Sep 30), B = to the day the clock was written down (Oct 1 - Nov 18), C = after (Nov 19 - Dec 24)."""
import collections, datetime as dt, json, os
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get("KRED_OUT", "/tmp/kred"); ET, LD = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
C = collections.defaultdict(list)
for m, s in (("gold", "KXGOLD15M"), ("silver", "KXSILVER15M")):
    for t, o, c, fs, ev, res, vol in json.load(open(f"{SRC}/{s}.json")):
        x = dt.datetime.fromisoformat(o.replace("Z", "+00:00")); e = x.astimezone(ET); d = str(e.date())
        if e.weekday() > 4 or not "2026-08-03" <= d <= "2026-12-24": continue
        try: mv = 1e4 * (float(ev) / float(fs) - 1)
        except (TypeError, ValueError, ZeroDivisionError): continue
        h = "10:15 London" if x.astimezone(LD).strftime("%H:%M") == "10:15" else e.strftime("%H:%M")
        C[(m, h, "A" if d <= "2026-09-30" else "B" if d <= "2026-11-18" else "C")].append((d, mv))
W = ["10:15 London", "16:00", "16:15", "16:30", "16:45", "17:00", "17:15", "17:30", "17:45", "18:00"]; out = {"about": __doc__, "windows": {}}
for m in ("gold", "silver"):
    for h in W:
        r = {}
        for p in "ABC":
            v = np.array([x for _, x in C.get((m, h, p), [])])
            if len(v) > 9:
                typ = float(np.median(np.abs(v)))
                r[p] = dict(n=len(v), mean=round(float(v.mean()), 1), middle=round(float(np.median(v)), 1), typical_size=round(typ, 1), t=round(float(v.mean() / v.std(ddof=1) * len(v) ** .5), 2), share_of_typical=round(float(np.median(v)) / typ, 2))
        out["windows"][f"{m} {h}"] = r
g = {h: dict(C[("gold", h, "A")]) for h in W}; d = sorted(set(g["17:00"]) & set(g["18:00"]) & set(g["16:45"])); f = lambda h: np.array([g[h][x] for x in d])
out["the closed hour, gold, Aug-Sep"] = dict(days=len(d), rose_1700=round(float((f("17:00") >= 0).mean()), 3), move_1700=round(float(f("17:00").mean()), 1), move_1800=round(float(f("18:00").mean()), 1),
    link_1700_with_1800=round(float(np.corrcoef(f("17:00"), f("18:00"))[0, 1]), 2), link_1645_with_1700=round(float(np.corrcoef(f("16:45"), f("17:00"))[0, 1]), 2))
json.dump(out, open(f"{HERE}/clock_why.json", "w"), indent=1)
for k, v in out["windows"].items(): print(k, v)
print(out["the closed hour, gold, Aug-Sep"])
