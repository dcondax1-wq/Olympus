"""Attack on '$100 of resting 1c bids collects $120 a day in rewards' (k-maker, part C). Uses its saved public books, programs and trades (read only).
Same orders, never re-picked: what do they earn on the later books, how long do the pots still run, how often would each have been filled in the 3 days before.   python reward_attack.py"""
import collections, datetime as dt, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{HERE}/../../kalshi_best_shot"); import lip
L = os.path.expanduser("~/.cache/kmaker/live"); J = lambda n: json.load(open(f"{L}/{n}.json")); ts = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
P = collections.defaultdict(list); O = J("chosen")["100|today"]; out = {"orders": [], "all pots end by": max(p["end_date"] for p in J("programs"))[:10]}
for p in J("programs"): P[p["market_ticker"]].append(p)
B = [J(n[:-5]) for n in sorted(os.listdir(L)) if n.startswith("rw_")]; T = J("rtape"); tot = [0.0] * len(B); left = 0.0
for k, (cost, usd, od) in O.items():
    p = P[k][0]; day = p["period_reward"] / 1e4 / (ts(p["end_date"]) - ts(p["start_date"])) * 86400; r = []
    for i, b in enumerate(B):
        if k not in b: r.append(None); continue
        v = sum(lip.reward_rate(b[k][2], b[k][3], s, q, n, float(p["target_size_fp"]), p["discount_factor_bps"] / 1e4, day) for s in ("yes", "no") for q, n in od[s]); r.append(round(v, 2)); tot[i] += v
    t0 = B[0][k][0]; h = (ts(p["end_date"]) - t0) / 3600; pay = lip.payout((r[0] or 0) * h / 24); left += pay; f = {}
    for s in ("yes", "no"):
        for q, n in od[s]:
            z = [x for x in T.get(k, []) if x.get("taker_side") != s]; pr = lambda x: float(x[f"{s}_price_dollars"]); c = lambda x: float(x["count_fp"])  # somebody sold to the bids on my side
            at = [x for x in z if ts(x["created_time"]) < t0]; f = {"sold at my price or lower, 3 days before": round(sum(c(x) for x in at if pr(x) <= q + 1e-9)), "of that through it": round(sum(c(x) for x in at if pr(x) < q - 1e-9)), "since the first book": round(sum(c(x) for x in z if ts(x["created_time"]) >= t0 and pr(x) <= q + 1e-9)),
                                                                    "ahead in the queue": round(lip.ahead(B[0][k][2 if s == "yes" else 3], q))}
    out["orders"].append({"market": k, "order": od, "stake": cost, "$ a day on each book": r, "pot $ a day": round(day, 2), "hours left in the pot": round(h, 1), "$ it can still pay": pay, "tape": k in T, **f})
out["$ a day, all orders, book by book"] = [round(x, 2) for x in tot]; out["$ these orders can still collect until the pots end"] = round(left, 2); out["minutes between books"] = [round((min(v[0] for v in b.values()) - min(v[0] for v in B[0].values())) / 60, 1) for b in B]
json.dump(out, open(f"{HERE}/reward_attack.json", "w"), indent=0)
for o in out["orders"]: print(o)
print({k: v for k, v in out.items() if k != "orders"})
