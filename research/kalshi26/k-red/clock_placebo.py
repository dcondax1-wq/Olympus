"""Attack 4: the same bet at EVERY other quarter hour, at the real ask, on days after the clock was found (Nov 19 - Dec 24 2026).
Buy at the ask at the end of the first minute (NO = 1 - YES bid), spread up to 10c, price up to 70c, fee in, hold to the result. If the clock is real it must stand out from its ~180 sisters."""
import collections, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np
sys.path.insert(0, "/home/user/kshare"); import kx
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get("KRED_OUT", "/tmp/kred"); ET, LD = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
A, Z = "2026-11-19", "2026-12-24"; M = []
for m, s in (("gold", "KXGOLD15M"), ("silver", "KXSILVER15M")):
    for t, o, c, fs, ev, res, vol in json.load(open(f"{SRC}/{s}.json")):
        e = dt.datetime.fromisoformat(o.replace("Z", "+00:00")).astimezone(ET)
        if A <= str(e.date()) <= Z and e.weekday() < 5 and res in ("yes", "no"): M.append((e.timestamp(), t, m, e.strftime("%H:%M"), str(e.date()), res))
M.sort(); Q = {}
for i in range(0, len(M), 36):                           # 100 at a time never answered: too many 1-minute rows in one request (about 130 requests in all)
    P = M[i:i + 36]; j = kx.get("markets/candlesticks", market_tickers=",".join(x[1] for x in P), start_ts=int(P[0][0]), end_ts=int(P[-1][0]) + 120, period_interval=1) or {}
    for x in j.get("markets", []): Q[x["market_ticker"]] = {k["end_period_ts"]: k for k in x["candlesticks"]}
B = []; skip = collections.Counter()
for o, t, m, h, d, res in M:
    k = Q.get(t, {}).get(int(o) + 60)
    try: yb, ya = float(k["yes_bid"]["close_dollars"]), float(k["yes_ask"]["close_dollars"])
    except (TypeError, KeyError): skip["no quote"] += 1; continue
    if ya - yb > .1001 or ya <= yb: skip["wide"] += 1; continue
    for side, p in (("UP", ya), ("DOWN", 1 - yb)):
        if .01 <= p <= .7: w = (res == "yes") == (side == "UP"); B.append((m, h, side, d, p, w, w - p - kx.fee(p)))
C = collections.defaultdict(list)
for b in B: C[b[:3]].append(b)
R = {k: (len(v), float(np.mean([x[5] for x in v])), float(np.mean([x[4] for x in v])), sum(x[6] for x in v) / sum(x[4] for x in v)) for k, v in C.items() if len(v) >= 15}
LIVE = [("gold", "05:15", "DOWN"), ("gold", "16:45", "UP"), ("silver", "16:45", "UP")]; OLD = [("silver", "05:15", "DOWN"), ("silver", "16:00", "DOWN")]
v = np.array([r[3] for r in R.values()]); rk = lambda k: int(1 + sum(x > R[k][3] for x in R.values())) if k in R else None
f = lambda k: dict(n=R[k][0], won=round(R[k][1], 3), price=round(R[k][2], 3), per1=round(R[k][3], 3), rank=rk(k)) if k in R else None
one = [b for k in LIVE for b in C[k]]; e, lo, hi, z = kx.boot([b[6] for b in one], [b[4] for b in one], [b[3] for b in one])
rng = np.random.default_rng(5); H = sorted({k[1] for k in R}); tri = []            # random clocks of the same shape: gold at one time, gold + silver together at another
D = {k: (sum(x[6] for x in C[k]), sum(x[4] for x in C[k])) for k in R}
while len(tri) < 20000:
    a, b = rng.choice(H, 2, replace=False); s1, s2 = rng.choice(["UP", "DOWN"], 2); K = [("gold", a, s1), ("gold", b, s2), ("silver", b, s2)]
    if all(k in D for k in K): tri.append(sum(D[k][0] for k in K) / sum(D[k][1] for k in K))
tri = np.array(tri)
out = dict(about=__doc__, windows=len(M), skipped=dict(skip), cells=len(R), everything_per1=round(sum(b[6] for b in B) / sum(b[4] for b in B), 4), live={" ".join(k): f(k) for k in LIVE}, paper_only={" ".join(k): f(k) for k in OLD},
           live_pool=dict(n=len(one), per1=round(e, 3), lo=round(lo, 3), hi=round(hi, 3)), random_clocks_as_good=round(float((tri >= e).mean()), 4), random_clock_spread=[round(float(x), 3) for x in np.percentile(tri, [5, 50, 95, 99])],
           best_10=[[*k, *(round(x, 3) for x in R[k])] for k in sorted(R, key=lambda k: -R[k][3])[:10]])
json.dump(out, open(f"{HERE}/clock_placebo.json", "w"), indent=1); print(json.dumps(out, indent=0)[600:])
