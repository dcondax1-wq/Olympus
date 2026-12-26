"""python research/memelab/captain/eth_check.py <ethereum.jsonl> : the captain's attack on the one plus of the odds lane, Ethereum coins held one hour. Own sums, only costs.py is shared."""
import collections, json, os, random, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from memelab import costs
U = [json.loads(l) for l in open(sys.argv[1])]


def back(a, b, tax=0.0, usd=100, ahead=0.0, buytax=0.0):
    """ahead = the buy fills this much higher and the sell this much lower: somebody trades in front of you."""
    if not a["liq"] or a["liq"] < 100 or not a["price"]:
        return None
    if not b["price"] or not b["liq"] or b["liq"] < 100:
        return 0.0
    fee = max(a.get("fee") if a.get("fee") is not None else .01, b.get("fee") or 0)
    r = costs.pool_round_trip(usd, a["liq"], a["price"] * (1 + ahead), b["liq"], b["price"] * (1 - ahead), fee, "ethereum", buytax, tax)
    return min(r["back"], b["liq"] / 2)


def row(name, v):                       # v = [(moment, back)]
    b = sorted(x for _, x in v)
    assert b, name
    g = collections.defaultdict(list)
    for m, x in v:
        g[m].append(x)
    g, r, boot = list(g.values()), random.Random(1), []
    for _ in range(3000):
        s = [x for q in r.choices(g, k=len(g)) for x in q]
        boot.append(st.mean(s))
    boot.sort()
    ms = sorted({m for m, _ in v})
    half = ms[len(ms) // 2]
    k = max(1, round(.05 * len(b)))
    f = lambda q: round(st.mean(q), 1) if q else None
    return dict(name=name, n=len(b), moments=len(g), median=round(st.median(b), 1), mean=f(b), range95=[round(boot[75], 1), round(boot[2924], 1)], no_best=f(b[:-1]), no_best3=f(b[:-3]), no_best_5pct=f(b[:-k]),
                zero=sum(x == 0 for x in b), ahead=sum(x > 100 for x in b), older=f([x for m, x in v if m < half]), newer=f([x for m, x in v if m >= half]))


out = []
at = lambda u, sec: next((l for l in u["looks"] if abs(l["t"] - u["pool"]["created"] - sec) < 30), None)
for wait in (60, 300):
    for end in (3900, 7500):            # looks exist at 65 and 125 minutes after birth
        for name, kw, keep in (("all", {}, None), ("real pool cash only (v2, v3)", {}, "x"), ("5% sell tax", {"tax": .05}, None), ("traded ahead of by 3% each way", {"ahead": .03}, None), ("both", {"tax": .05, "ahead": .03}, None),
                               ("real pool cash only, 10% tax each way (an assumption)", {"tax": .1, "buytax": .1}, "x"), ("real pool cash only, 20% tax each way (an assumption)", {"tax": .2, "buytax": .2}, "x")):
            v = []
            for u in U:
                if keep and u["pool"]["dex"] == "uniswap-v4":
                    continue
                a, b = at(u, wait), at(u, end)
                x = back(a, b, **kw) if a and b else None
                if x is not None:
                    v.append((u["moment"], x))
            out.append(dict(row(name, v), bought_s=wait, sold_s=end))
json.dump(out, open(os.path.join(HERE, sys.argv[2] if len(sys.argv) > 2 else "eth_check.json"), "w"), indent=0)
for o in out:
    print(o)
