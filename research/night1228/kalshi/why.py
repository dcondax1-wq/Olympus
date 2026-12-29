"""Why does K8 work? Inside its quarter hours: at which minute is the market surprised (a fair price does not drift)? Also: the auction cells with the sign turned, and how many 'good' cells luck gives. -> why.json"""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
M = {m["t"]: m for m in markets()}; Q = new_quotes(); C = dict(Q)
if os.path.exists(f"{K}/legs.jsonl"): C.update({j["k"]: j["c"] for j in map(json.loads, open(f"{K}/legs.jsonl"))})
L3 = {("GOLD", "05:15"): False, ("GOLD", "16:45"): True, ("SILVER", "16:45"): True}; out = {}
def path(c, o, side, won):                                   # middle price of our side at the end of minute 1..14, then the payout; None if a minute is missing
    d = {(k[0] - o) // 60: k for k in c}; v = []
    for i in range(1, 15):
        k = d.get(i)
        if k is None or k[3] is None or k[6] is None: v.append(v[-1] if v else None)
        else: m = (k[3] + k[6]) / 2; v.append(m if side else 1 - m)
    return None if v[0] is None else v + [float(won)]
for (s, h), sd in L3.items():
    for b, (a, z) in (("FIND", FIND), ("NEW", NEW)):
        P = [p for t, c in C.items() if t in M and M[t]["s"] == s and M[t]["h"] == h and a <= M[t]["d"] <= z and (p := path(c, M[t]["o"], sd, M[t]["up"] == sd))]
        if len(P) < 8: continue
        P = np.array(P); d = P[:, [0, 3, 6, 9, 11, 13, 14]]; g = np.diff(d, axis=1) * 100; se = g.std(0, ddof=1) / len(P) ** .5
        out[f"{s} {h} {'UP' if sd else 'DOWN'} {b}"] = dict(n=len(P), price_by_minute=[round(100 * float(x), 1) for x in P.mean(0)], gain_cents={k: [round(float(m), 1), round(float(m / e), 1)] for k, m, e in zip(("min 1-4", "4-7", "7-10", "10-12", "12-14", "last minute"), g.mean(0), se)})
loc = lambda m, tz: D.datetime.fromtimestamp(m["o"], tz).strftime("%H:%M"); ML = list(M.values())
for s, h, nm in (("PLATINUM", "09:45", "London AM"), ("PLATINUM", "14:00", "London PM"), ("PALLADIUM", "09:45", "London AM"), ("PALLADIUM", "14:00", "London PM")):
    f = [not m["up"] for m in ML if m["s"] == s and FIND[0] <= m["d"] <= FIND[1] and loc(m, LD) == h]
    B = [(m["d"], p, not m["up"]) for m in ML if m["s"] == s and NEW[0] <= m["d"] <= NEW[1] and loc(m, LD) == h and m["t"] in Q and (p := ask(Q[m["t"]], m["o"], 1, False)) and p <= .7]; out[f"turned sign: {s} after {nm} auction, DOWN"] = dict(find_n=len(f), find_won=round(float(np.mean(f)), 3), new=stat(B))
J = json.load(open(HERE + "/scan.json")); cells = [(k, v["find"]["won"], v["find"]["z"], v["new_real"].get("per1", -1)) for g in ("W1", "W2") for k, v in J[g].items()]
both = [k for k, w, z, p in cells if w > .5 and p > 0]; fz = lambda z: ND.cdf(z); out["reasoned windows above zero in both blocks"] = dict(cells=len(cells), both=both, expected_by_luck=round(len(cells) * float(np.mean([w > .5 for _, w, _, _ in cells])) * float(np.mean([p > 0 for *_, p in cells])), 1))
json.dump(out, open(HERE + "/why.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
