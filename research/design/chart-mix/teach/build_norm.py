"""The day teacher's counts, from recorded bars only (data/NQ_5m.csv, read only). Writes norm.js (window.TEACH_NORM).

    python -I build_norm.py

days    for each recorded day, one entry per 5-minute slot from 6 PM (slot 0) to 4 PM (slot 263):
          med   the middle (median) high-minus-low of that same slot over the 60 sessions before the day
          rank  how many of those 60 sessions had a SMALLER high-minus-low in that slot than the day's own bar
nq      Dec 22, 23 only, 9:30 AM on: NQ's own candle (o, h, l, c in quarter points over `base`) from the recording that also counted bought and
        sold (src/strip_*.json). The chart's bars (data/NQ_5m.csv) are the micro contract: the middle difference is half a point
hist    counts since Oct 2021, up to the day before the first recorded day (nothing of the four days is in them):
          breaks  a level goes for the first time that session (a 5-minute bar trades past it, and the close before was still inside): 30 minutes after that bar closed, was price
                  still past the level? n = breaks, kept = still past it
          big     a New York bar (9:30 AM to 3:25 PM) at least 1.8 times its normal range that closed away from its open:
                  30 minutes after its close, was price further the same way? n, same"""
import json, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); CSV = "/home/user/olympus/data/NQ_5m.csv"
DAYS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]
d = pd.read_csv(CSV).drop_duplicates("time").sort_values("time")
w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
d["w"] = w
s = w + pd.Timedelta(hours=6)                                     # the session's own day: 6 PM belongs to the next date
d["day"], d["slot"] = s.dt.strftime("%Y-%m-%d"), (s.dt.hour * 60 + s.dt.minute) // 5
d["rng"] = d.high - d.low
d = d[d.slot < 264]
cols = {k: d.pivot_table(index="day", columns="slot", values=v, aggfunc="first").reindex(columns=range(264)) for k, v in dict(o="open", h="high", l="low", c="close", r="rng").items()}
R = cols["r"]; days = list(R.index); A = {k: v.to_numpy() for k, v in cols.items()}
out = {"days": {}, "hist": {}, "since": days[0]}
def med60(i, j):
    x = A["r"][:i, j]; x = x[~np.isnan(x)][-60:]
    return x
for day in DAYS:
    i = days.index(day); med, rank, n = [], [], []
    for j in range(264):
        x = med60(i, j); v = A["r"][i, j]
        med.append(round(float(np.median(x)), 3) if len(x) == 60 else None)
        rank.append(int((x < v).sum()) if len(x) == 60 and not np.isnan(v) else None)
    out["days"][day] = {"med": med, "rank": rank}
last = days.index(DAYS[0])
# ---- levels: the same windows as the planner's (previous day session, overnight, Asia 8 PM to midnight, London 2 to 5 AM, first half hour)
sl = lambda h, m=0: ((h + 6) % 24 * 60 + m) // 5
W = {"on": (0, sl(9, 30)), "as": (sl(20), sl(0)), "lo": (sl(2), sl(5)), "or": (sl(9, 30), sl(10))}
br = {}; big = [0, 0]; allup = [0, 0]
with np.errstate(all="ignore"):
    import warnings; warnings.simplefilter("ignore")
    for i in range(61, last):
        H, L, C, O = A["h"][i], A["l"][i], A["c"][i], A["o"][i]
        if np.isnan(C[sl(9, 30):sl(15, 55) + 1]).any(): continue   # whole New York days only
        lv = []
        for k, (a, b) in W.items(): lv += [(k, np.nanmax(H[a:b]), 1, b), (k, np.nanmin(L[a:b]), -1, b)]
        ph, pl = A["h"][i - 1][sl(9, 30):], A["l"][i - 1][sl(9, 30):]
        if not np.isnan(ph).all(): lv += [("pd", np.nanmax(ph), 1, 0), ("pd", np.nanmin(pl), -1, 0)]
        for k, p, up, fr in lv:
            was = np.concatenate([[O[0]], C[:-1]])                       # the close before: price must come from the inner side
            hit = np.where(((H[fr:] > p) if up > 0 else (L[fr:] < p)) & ((was[fr:] - p) * up <= 0))[0]
            if not len(hit): continue
            j = fr + hit[0]
            if j + 6 > 263 or np.isnan(C[j + 6]): continue
            e = br.setdefault(k, [0, 0]); e[0] += 1; e[1] += int((C[j + 6] - p) * up > 0)
        for j in range(sl(9, 30), sl(15, 25)):
            m = np.median(med60(i, j)) if (H[j] - L[j]) > 0 else 0
            if m and (H[j] - L[j]) >= 1.8 * m and C[j] != O[j]:
                u = np.sign(C[j] - O[j]); big[0] += 1; big[1] += int((C[j + 6] - C[j]) * u > 0)
out["hist"] = {"breaks": {"n": sum(v[0] for v in br.values()), "kept": sum(v[1] for v in br.values()), "by": br}, "big": {"n": big[0], "same": big[1]}, "from": days[61], "to": days[last - 1]}
for day in DAYS:
    i = days.index(day); base = int(np.nanmin(A["l"][i])); q = lambda v: int(round((v - base) * 4)); nq = {}
    if day >= "2026-12-01":
        for b in json.load(open(os.path.join(HERE, "src", f"strip_{day}.json")))["bars"]: h, m = map(int, b["t"].split(":")); nq[sl(h, m)] = [b[k] for k in "ohlc"]
    else: continue
    df = [max(abs(v[z] - A["ohlc"[z]][i, k]) for z in range(4)) for k, v in nq.items() if not np.isnan(A["o"][i, k])]
    print(day, len(nq), "NQ candles; middle difference from the chart's", float(np.median(df)), "worst", max(df)); out["days"][day].update(base=base, nq={str(k): [q(x) for x in v] for k, v in sorted(nq.items())})
open(os.path.join(HERE, "norm.js"), "w").write("/* made by build_norm.py from data/NQ_5m.csv: see its head for what each number means */\n(function (r) { r.TEACH_NORM = " + json.dumps(out, separators=(",", ":")) + "; if (typeof module !== 'undefined') module.exports = r.TEACH_NORM; })(typeof window !== 'undefined' ? window : globalThis);\n")
print(json.dumps(out["hist"])); 
for day, t in (("2026-12-23", sl(9, 40)), ("2026-12-23", sl(10, 15))):
    i = days.index(day); print(day, t, {k: A[k][i, t] for k in "ohlc"}, "range", A["r"][i, t], "med", out["days"][day]["med"][t], "x", A["r"][i, t] / out["days"][day]["med"][t], "rank", out["days"][day]["rank"][t])
