"""P: price caps and waiting for a dip on K8's three legs. D: the same drift through the daily and hourly ladders. Real asks, fee in. -> entry.json"""
import json, csv, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
M = {m["t"]: m for m in markets(["GOLD", "SILVER"])}; L3 = {("GOLD", "05:15"): False, ("GOLD", "16:45"): True, ("SILVER", "16:45"): True}; out = {}
bets = [dict(r, price=float(r["price"]), won=r["won"] == "True") for r in csv.DictReader(open(HERE + "/k8_bets.csv")) if r["live"] == "True"]; blk = lambda d: "FIND" if d <= FIND[1] else "NEW"
for b in ("FIND", "NEW"):
    out[f"plain rule, {b}"] = stat([(r["day"], r["price"], r["won"]) for r in bets if blk(r["day"]) == b])
    for c in (.50, .55, .60, .65, .70): out[f"cap {int(c * 100)}c, {b}"] = stat([(r["day"], r["price"], r["won"]) for r in bets if blk(r["day"]) == b and r["price"] <= c + 1e-9])
C = {j["k"]: j["c"] for j in map(json.loads, open(f"{K}/legs.jsonl"))}
for t, c in new_quotes().items():
    if t in M and (M[t]["s"], M[t]["h"]) in L3: C[t] = c
W = [(M[t], L3[(M[t]["s"], M[t]["h"])], c) for t, c in C.items() if t in M and FIND[0] <= M[t]["d"] <= NEW[1]]; out["windows with minute prices"] = {b: sum(blk(m["d"]) == b for m, _, _ in W) for b in ("FIND", "NEW")}
for b in ("FIND", "NEW"):
    ref = [(m["d"], ask(c, m["o"], 1, sd), m["up"] == sd) for m, sd, c in W if blk(m["d"]) == b]; out[f"minute-1 ask, up to 70c, {b}"] = stat([r for r in ref if r[1] is not None and r[1] <= .7])
    for lim in (.45, .40, .35, .30):
        for mins in (5, 10):
            B = []
            for m, sd, c in W:
                if blk(m["d"]) != b: continue
                for k in c:                                  # from minute 2 on: minute 1 holds the opening jump
                    mi = (k[0] - m["o"]) // 60
                    if not 2 <= mi <= mins: continue
                    lowest = k[4] if sd else (None if k[2] is None else 1 - k[2])        # lowest ask of our side in that minute
                    if lowest is not None and .02 < lowest <= lim + 1e-9: B.append((m["d"], lim, m["up"] == sd)); break
            out[f"wait for {int(lim * 100)}c within {mins} min, {b}"] = stat(B)
# D ladders
def lad(rows, side, target, ts):                             # rows: (won, candles) of one metal-day; buys the strike whose ask is nearest the target
    best = None
    for w, c in rows:
        for k in c:
            if k[0] == ts and k[3] is not None and k[6] is not None and 0 < k[6] - k[3] <= .1001:
                a = k[6] if side else round(1 - k[3], 4)
                if abs(a - target) <= .15 and .02 < a < .98 and (best is None or abs(a - target) < best[0]): best = (abs(a - target), a, w)
    return best
try:
    G = {}
    for j in map(json.loads, open(f"{K}/ladder.jsonl")): G.setdefault((j["s"], j["d"], j["o"]), []).append((j["res"] == "yes", j["c"]))
    for b in ("FIND", "NEW"):
        for tg in (.5, .3, .7):
            for s in ("GOLD", "SILVER"):
                B = [(d, x[1], x[2]) for (ss, d, o), v in G.items() if ss == s and blk(d) == b and (x := lad(v, True, tg, o + 60))]; out[f"daily ladder {s} 16:46 UP near {int(tg * 100)}c, {b}"] = stat(B)
    out["ladder metal-days"] = len(G)
    H = [json.loads(l) for l in open(f"{K}/hourly.jsonl")]
    for s in ("GOLD", "SILVER"): out[f"hourly ladder {s} 05:16 DOWN near 50c, NEW"] = stat([(j["d"], x[1], x[2]) for j in H if j["s"] == s and (x := lad([(m[2] == "no", m[3]) for m in j["m"]], False, .5, j["o"] + 60))])
except FileNotFoundError as e: print("not on file yet:", e)
json.dump(out, open(HERE + "/entry.json", "w"), indent=1)
for k, v in out.items(): print(k, "|", f"n {v['n']} won {v.get('won')} at {v.get('price')} -> {v.get('per1', 0) * 100:+.1f}% ({v.get('lo', 0) * 100:+.0f} to {v.get('hi', 0) * 100:+.0f}) = {v.get('cents')}c a contract" if isinstance(v, dict) and "n" in v else v)
