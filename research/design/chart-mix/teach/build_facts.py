"""Joins the teacher's data file (facts.js, window.TEACH_FACTS) from
  norm.js                       my own counts from data/NQ_5m.csv (build_norm.py)
  ../shared/brain/history.json  the shared candle reader's normal size per clock time, so every tab says the same number
and adds, from data/NQ_5m.csv (python -I build_facts.py):
  run    the usual longest run of a New York session: the middle of the 60 sessions before (the largest rise from a low to a later high, or fall from a high
         to a later low, 9:30 AM to 4 PM, on 5-minute bars; inside one bar the high and the low are not chained)
  night  the same for the largest move inside two hours (24 bars) between 6 PM and 9:30 AM
  hist.night   sessions whose high or low (6 PM to 4 PM) was made before 9:30 AM: k of n
  hist.near    distance of the 4 PM close from the last 4 PM close, as a share of the session's high minus low: how many of n sessions ended nearer than each recorded day
  hist.bounce  the largest move against the longest New York run, inside that run, as a share of it: the middle of n sessions
All hist counts end the day before the first recorded day. Sessions with a missing New York bar, or more than 6 missing night bars, are left out."""
import json, os, re
import numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); N = json.loads(re.search(r"TEACH_NORM = (\{.*\});? ?if", open(H + "/norm.js").read()).group(1)); B = json.load(open(H + "/../shared/brain/history.json"))
d = pd.read_csv("/home/user/olympus/data/NQ_5m.csv").drop_duplicates("time").sort_values("time")
w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None); s = w + pd.Timedelta(hours=6)
d["day"], d["slot"] = s.dt.strftime("%Y-%m-%d"), (s.dt.hour * 60 + s.dt.minute) // 5
d = d[d.slot < 264]; P = {k: d.pivot_table(index="day", columns="slot", values=v, aggfunc="first").reindex(columns=range(264)) for k, v in dict(h="high", l="low", c="close").items()}
days = list(P["h"].index); A = {k: v.to_numpy() for k, v in P.items()}; OP = 186
def run(h, l, win):
    """largest move between two bars at most win - 1 apart: (points, from, to, up)"""
    best = (0, 0, 0, 0); n = len(h)
    for i in range(n - 1):
        x, y = h[i + 1:i + win], l[i + 1:i + win]
        if np.isnan(x).all() or np.isnan(h[i]): continue
        j, k = int(np.nanargmax(x)), int(np.nanargmin(y))
        if x[j] - l[i] > best[0]: best = (x[j] - l[i], i, i + 1 + j, 1)
        if h[i] - y[k] > best[0]: best = (h[i] - y[k], i, i + 1 + k, 0)
    return best
day_run, night_run = {}, {}
for i, day in enumerate(days):
    h, l = A["h"][i], A["l"][i]
    if (~np.isnan(h[OP:])).sum() >= 60: day_run[day] = run(h[OP:], l[OP:], 999)[0]
    if np.isnan(h[:OP]).sum() <= 6: night_run[day] = run(h[:OP], l[:OP], 24)[0]
day_run, night_run = pd.Series(day_run), pd.Series(night_run)
F, T0 = min(N["days"]), N["hist"]["from"]; night = [0, 0]; near, bounce = [], []
own = {}
for i, day in enumerate(days):
    if day < T0 or (day >= F and day not in N["days"]): continue
    h, l, c = (A[k][i] for k in "hlc")
    if day < F and (np.isnan(c[OP:]).any() or np.isnan(c[:OP]).sum() > 6): continue
    r = np.nanmax(h) - np.nanmin(l); last = c[~np.isnan(c)][-1]; prev = A["c"][i - 1][263]; q = abs(last - prev) / r if not np.isnan(prev) else None
    if day in N["days"]: own[day] = q; continue
    night[0] += 1; night[1] += int(np.nanargmax(h) < OP or np.nanargmin(l) < OP)
    if q is not None: near.append(q)
    g, a, b, up = run(h[OP:], l[OP:], 999); x, y = h[OP:], l[OP:]; m, k = (x[a] if up else y[a]), 0
    for j in range(a + 1, b + 1): k = max(k, m - y[j] if up else x[j] - m); m = max(m, x[j]) if up else min(m, y[j])
    bounce.append(k / g)
out = {"since": T0, "to": N["hist"]["to"], "hist": {k: N["hist"][k] for k in ("breaks", "big")}, "days": {}}; out["hist"]["breaks"].pop("by", None)
out["hist"]["night"] = {"n": night[0], "k": night[1]}; out["hist"]["near"] = {"n": len(near), "k": {x: int((np.array(near) < own[x]).sum()) for x in own}}; out["hist"]["bounce"] = {"n": len(bounce), "mid": round(float(np.median(bounce)), 3)}
for day, x in N["days"].items():
    p, q = day_run[day_run.index < day].tail(60), night_run[night_run.index < day].tail(60); assert len(p) == len(q) == 60
    out["days"][day] = {"med": B["days"][day]["med"], "rank": x["rank"], "run": round(float(p.median()), 2), "night": round(float(q.median()), 2)}
    print(day, "usual longest run", out["days"][day]["run"], "usual night move", out["days"][day]["night"], "own share", own[day])
print(out["hist"], out["since"], out["to"])
open(H + "/facts.js", "w").write("/* made by build_facts.py from recorded files */\n(function (r) { r.TEACH_FACTS = " + json.dumps(out, separators=(",", ":")) + "; if (typeof module !== 'undefined') module.exports = r.TEACH_FACTS; })(typeof window !== 'undefined' ? window : globalThis);\n")
