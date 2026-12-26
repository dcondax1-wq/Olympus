"""python research/memelab/captain/pool_check.py <folder of collect.py> : new coins met tonight, $100 in at the first look, out about 30 or 60 minutes later. Writes pool_check.json.
DexScreener shows no pool money for coins still on a launch curve. Those are shown two ways: `kind` = price believed, pool money grown with it (the best case), and `strict` = left at unknown."""
import collections, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from memelab import costs
D = sys.argv[1]
L, P = collections.defaultdict(list), {}
for l in open(os.path.join(D, "looks.jsonl")):
    r = json.loads(l); L[r["id"]].append(r)
for l in open(os.path.join(D, "pools.jsonl")):
    r = json.loads(l); P.setdefault(r["id"], r)
out = []
for chain in ("solana", "base", "bsc"):
    for wait in (1800, 3600):
        for way in ("kind", "strict"):
            c, v = collections.Counter(), []
            for i, p in P.items():
                if not i.startswith(chain + ":"):
                    continue
                c["met"] += 1
                if not p["price"] or not p["liq"] or p["liq"] < 100:
                    c["no_money_at_first_look"] += 1
                    continue
                s = next((s for s in L[i] if p["t"] + wait <= s["t"] <= p["t"] + wait * 1.5), None)
                if s is None:
                    c["not_looked_yet"] += 1
                    continue
                if not s["found"] or not s["price"] or (s["liq"] is not None and s["liq"] < 100):
                    v.append(0.0)
                    continue
                q = s["liq"]
                if q is None:
                    c["no_pool_money_shown"] += 1
                    if way == "strict":
                        continue
                    q = p["liq"] * (s["price"] / p["price"]) ** .5
                v.append(costs.pool_round_trip(100, p["liq"], p["price"], q, s["price"], .0125, chain)["back"])
            if not v:
                continue
            v.sort()
            k = max(1, round(.05 * len(v)))
            u = c["no_pool_money_shown"] if way == "strict" else 0
            f = lambda q: round(st.mean(q), 2) if q else None
            out.append(dict(chain=chain, minutes=wait // 60, way=way, **c, n=len(v), zero=sum(x == 0 for x in v), ahead=sum(x > 100 for x in v), median=round(st.median(v), 2), mean=f(v), no_best=f(v[:-1]), no_best_5pct=f(v[:-k]),
                            mean_unknown_as_dead=round(sum(v) / (len(v) + u), 2)))
json.dump(out, open(os.path.join(HERE, "pool_check.json"), "w"), indent=0)
for o in out:
    print(o)
