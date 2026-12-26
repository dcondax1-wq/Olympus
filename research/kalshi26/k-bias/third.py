"""the third reading: film review scores (KXRT) closed before Nov 5 2026, buy NO in the first hour with a real book.  python third.py fetch | read"""
import collections, gzip, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from common import *
import kx, study
L = [m for m in map(json.loads, gzip.open(f"{OUT}/hist2.jsonl.gz", "rt")) if m["s"] == "KXRT" and m["ct"] < study.NOV5 and m["vol"] > 0]; D = f"{OUT}/third"; os.makedirs(D, exist_ok=True)
ev = collections.defaultdict(list)
for m in sorted(L, key=lambda m: m["t"]): ev[m["e"]].append(m)
rng = random.Random(27); es = sorted(ev); rng.shuffle(es); P = {e: rng.sample(ev[e], min(2, len(ev[e]))) for e in es}; Q = [P[e][0] for e in es] + [P[e][1] for e in es if len(P[e]) > 1]
def one(m):
    p = f"{D}/{m['t'].replace('/', '_')}.json"; a = m["ot"] // 3600 * 3600
    if os.path.exists(p) or os.path.exists(f"{D}/stop"): return
    d = kx.get(f"historical/markets/{m['t']}/candlesticks", start_ts=a, end_ts=min(m["ct"], a + 21 * 86400) + 3600, period_interval=60) or {}; z = {}
    for c in d.get("candlesticks", []):
        b, x = c.get("yes_bid") or {}, c.get("yes_ask") or {}; z[c["end_period_ts"]] = [f(b.get("open")), f(b.get("close")), f(x.get("open")), f(x.get("close")), f(c.get("volume")) or 0]
    json.dump(z, open(p, "w"))
if sys.argv[1] == "fetch":
    print("films", len(es), "markets", len(L), "drawn", len(Q), flush=True)
    with ThreadPoolExecutor(16) as p: list(p.map(one, Q))
else:
    R = {"no": [], "yes": []}; got = 0
    for m in Q:
        p = f"{D}/{m['t'].replace('/', '_')}.json"
        if not os.path.exists(p): continue
        k = json.load(open(p)); got += 1; t = study.first_book(m, k) if k else None; q = study.quote(k, t) if t else None
        if not q: continue
        b, a, nb, na, _ = q; y = m["res"] == "yes"
        for s, pr, w in (("yes", max(a, na) if na else None, y), ("no", max(1 - b, 1 - nb) if nb else None, not y)):
            if pr is None or not .03 - 1e-9 <= pr < .9701: continue
            pr = round(pr, 4); fe = study.fee(pr, 1); R[s].append(dict(t=m["t"], e=m["e"], day=time.strftime("%Y-%m-%d", time.gmtime(m["ct"] - 18000)), at=t, p=pr, fee=fe, won=int(w), pnl=round(w - pr - fe, 4), side=s))
    out = dict(at=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), fetched=got, films=len(es), no=study.stat(R["no"]), yes=study.stat(R["yes"])); json.dump(out, open(f"{HERE}/third.json", "w"), indent=1); print(json.dumps(out))
