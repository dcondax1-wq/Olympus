"""python fetch_before.py OUTDIR FROM TO -> OUTDIR/before.jsonl: minute bid/ask of the daily gold / silver ladder around 05:15 and 16:45 ET.
Strikes are found from the previous settle and prices up to 05:15 / 16:44 only (never the day's settle). About 8 requests a metal-day, resumable. Public GET."""
import sys, os, json, datetime as D, collections, random
from statistics import NormalDist
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kalshi27-combos")); import kget
kget.GAP = 0.6; O, A, Z = sys.argv[1:4]; OUT = f"{O}/before.jsonl"; ET, LD = ZoneInfo("America/New_York"), ZoneInfo("Europe/London"); N = NormalDist()
f = lambda x: float(x) if x not in (None, "") else None; p = lambda s: int(D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
done = {(j["s"], j["d"]) for j in map(json.loads, open(OUT))} if os.path.exists(OUT) else set(); JOB = []
for s in ("KXGOLDD", "KXSILVERD"):
    E = collections.OrderedDict()
    for l in open(f"{O}/ld_{s}.jsonl"):
        r = json.loads(l); E.setdefault(r[1], []).append(r)
    prev = None
    for e, R in E.items():
        d = str(D.datetime.fromtimestamp(p(R[0][3]), ET).date())
        if A <= d <= Z and prev and (s, d) not in done: JOB.append((s, d, R, prev))
        prev = f(R[0][7]) or prev
random.Random(28).shuffle(JOB); print(len(JOB), "metal-days", flush=True)


def candles(t, a, b, old):
    if old: j = kget.get(f"/historical/markets/{t}/candlesticks", start_ts=a, end_ts=b, period_interval=1)
    else: j = kget.get(f"/series/{t.split('-')[0]}/markets/{t}/candlesticks", start_ts=a, end_ts=b, period_interval=1)
    g = lambda k, x, w: f((k.get(x) or {}).get(w, (k.get(x) or {}).get(w + "_dollars")))
    return {k["end_period_ts"]: [g(k, "yes_bid", "close"), g(k, "yes_ask", "close"), g(k, "yes_bid", "open"), g(k, "yes_ask", "open")] for k in j.get("candlesticks", [])}


def mid(c, ts):                                             # last quote at or before ts (quotes carry forward)
    k = [x for x in c if x <= ts]
    if not k: return None
    b, a = c[max(k)][:2]
    return None if a is None else ((b or 0) + a) / 2


with open(OUT, "a") as fh:
    for n, (s, d, R, prev) in enumerate(JOB):
        day = D.date.fromisoformat(d); et = lambda h, m: int(D.datetime(day.year, day.month, day.day, h, m, tzinfo=ET).timestamp())
        am = int(D.datetime(day.year, day.month, day.day, 10, 15, tzinfo=LD).timestamp()); a, b = am - 1800, et(17, 0); K = {r[5]: r[0] for r in R if p(r[2]) <= a}; old = b < 1795132800; C = {}
        if len(K) < 5 or p(R[0][3]) != b: fh.write(json.dumps(dict(s=s, d=d, skip="opened late or short day")) + "\n"); continue
        sig = prev * (.009 if "GOLD" in s else .018); near = lambda x: min((k for k in K if k not in C), key=lambda k: abs(k - x), default=None)
        def add(x):
            k = near(x)
            if k is not None: C[k] = candles(K[k], a, b, old)
            return k
        k = add(prev); spot = prev
        for _ in range(4):                                  # walk to the price at 05:15
            m = mid(C[k], am) if k is not None else None
            if m is None: break
            spot = k + N.inv_cdf(min(max(m, .02), .98)) * sig
            if .2 <= m <= .8: break
            k = add(spot)
        for q in (-.5, -.2, .2, .5): add(spot + q * sig)
        t = et(16, 44)
        for _ in range(7):                                  # the two strikes around the price at 16:44
            M = {x: mid(c, t) for x, c in C.items()}; up = [x for x, m in M.items() if m is not None and m >= .5]; dn = [x for x, m in M.items() if m is not None and m < .5]
            lo, hi = max(up, default=None), min(dn, default=None)
            if lo is None: x = min(dn, default=spot) - sig * .6
            elif hi is None: x = max(up) + sig * .6
            else:
                I = [k for k in K if lo < k < hi and k not in C]
                if not I: break
                x = (lo + hi) / 2 if len(I) > 1 else I[0]
                x = min(I, key=lambda k: abs(k - x))
            if near(x) is None: break
            add(x)
        fh.write(json.dumps(dict(s=s, d=d, am=am, ev=R[0][7], prev=prev, c={str(x): c for x, c in C.items()}), separators=(",", ":")) + "\n"); fh.flush()
        if n % 10 == 0: print(n, s, d, len(C), kget.N, flush=True)
print("DONE", kget.N)
