#!/usr/bin/env python3
"""B2x: the frozen long-shot rule on older days, beside the first days. -> results_bx.json"""
import glob, json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
import kx
NY = ZoneInfo("America/New_York"); day = lambda t: dt.datetime.fromtimestamp(t, NY).strftime("%m-%d"); NEW = dt.datetime(2026, 11, 15, tzinfo=NY).timestamp()
D = {}
for p in sorted(glob.glob(os.path.join(DAT, "daily_*.json.gz")) + glob.glob(os.path.join(DAT, "old_*.json.gz"))):
    for r in gz(p):
        if r.get("sure", True) or abs(r["ev"] / r["k"] - 1) > 5e-4: D.setdefault(r["t"], r)
R, B = [], {}
S0 = {}
for h in (20, 12, 6, 3, 1):
    for r in D.values():
        x = next((x for x in r["q"] if x[0] == h), None)
        if not x or x[1] is None or x[2] is None or not 0 < x[1] < x[2] < 1 or x[2] - x[1] > .051: continue
        b, a = x[1], x[2]; yes = r["ev"] > r["k"]; o = "old" if r["c"] < NEW else "first"
        mk = lambda side, p: dict(t=r["t"], side=side, p=round(p, 4), fee=fee(p), win=int(yes == (side == "yes")), ct=r["c"], day=day(r["c"]), dec=r["c"] - h * 3600, vol=x[3], mid=(a + b) / 2)
        if .03 <= a <= .12: B.setdefault(("NO long shot", h), []).append(mk("no", 1 - b)); B.setdefault(("YES long shot (mirror)", h), []).append(mk("yes", a)); B.setdefault(("NO long shot " + r["sym"], h), []).append(mk("no", 1 - b))
        if .03 <= 1 - b <= .12: B.setdefault(("same rule, strikes BELOW (buy YES)", h), []).append(mk("yes", a)); B.setdefault(("both tails", h), []).append(mk("yes", a))
        if .03 <= a <= .12: B.setdefault(("both tails", h), []).append(mk("no", 1 - b))
        for side, p in (("yes", a), ("no", 1 - b)):
            if .85 <= p <= .95: B.setdefault(("favourite", h), []).append(mk(side, p))
for k in sorted(B, key=str):
    r = row(B[k], NEW, " ".join(map(str, k)) + " (D = older days)"); b = B[k]
    if k[0].startswith("NO long"): r["yes_hits"] = sum(1 - x["win"] for x in b); r["yes_expected_at_mid"] = round(sum(x["mid"] for x in b), 1); r["median_hour_volume"] = float(np.median([x["vol"] or 0 for x in b])); print("      losses", r["yes_hits"], "expected at the middle price", r["yes_expected_at_mid"], "median contracts traded that hour", r["median_hour_volume"])
    R.append(r)
sp = {c: r["ev"] for r in D.values() if r["sym"] == "BTC" for c in [r["c"]]}; cs = sorted(sp); mv = [math.log(sp[b] / sp[a]) for a, b in zip(cs, cs[1:]) if b - a < 90000]
print("bitcoin over these days: %.0f -> %.0f, down on %d of %d days" % (sp[cs[0]], sp[cs[-1]], sum(m < 0 for m in mv), len(mv)))
# one bet a day (all strikes of a day share the dollar): the honest unit
x = {}
for y in B.get(("NO long shot", 20), []): x.setdefault((y["day"], y["ct"]), []).append((y["win"] - y["p"] - y["fee"]) / (y["p"] + y["fee"]))
v = np.array([np.mean(z) for z in x.values()]); print("per day: n %d mean %+.4f worst %+.3f losing days %d" % (len(v), v.mean(), v.min(), (v < 0).sum()))
json.dump(dict(rows=R, per_day=dict(n=len(v), mean=float(v.mean()), worst=float(v.min()), losing_days=int((v < 0).sum()))), open(os.path.join(HERE, "results_bx.json"), "w"), indent=1)
json.dump({" ".join(map(str, k)): z for k, z in B.items()}, gzip.open(os.path.join(DAT, "bets_bx_raw.json.gz"), "wt"))
