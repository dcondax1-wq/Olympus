"""Past verdicts and the two traps (PREREG addendum 3). (a) ideas whose trade is set by a % of price, on the raw contract price; (b) old rules whose only failure was a
coin-flip test, from the stored results. python -X utf8 past.py -> past.json"""
import json, os
import numpy as np, pandas as pd
import core as K, score as SC, ten as X
B = K.days("NQ"); ND = len(B.days); rolls = json.load(open(os.path.join(K.ROOT, "data", "NQ_rolls.json")))["rolls"]; out = {}
OFF = np.array([sum(r["gap"] for r in rolls if r["switch_t"] > B.t[k, 0]) for k in range(ND)]); m = X.M("NQ")
out["points_added"] = {y: dict(points=round(float(OFF[[d[:4] == y for d in B.days]].mean())), pct_of_real_price=round(100 * float(np.mean([OFF[k] / (B.O[k, 0] - OFF[k]) for k in range(ND) if B.days[k][:4] == y])), 1)) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}; print(out["points_added"])


def gap(frac, raw):                                                    # revert S2 / S3: opening gap of 0.10% to 0.50% of the close, faded at 09:30, stop one gap away, goal = all / half of it
    T = []
    for k in range(1, ND):
        o, pc = B.O[k, 0], B.dc[k - 1]; g = o - pc; p = abs(g) / (pc - (OFF[k] if raw else 0))
        if .0010 <= p < .0050: d = -1 if g > 0 else 1; T.append((k, -1, d, o - d * abs(g), o + d * frac * abs(g)))
    return T


def run(S):
    T = []
    for k, j, d, st, tg in S:
        t = K.walk(B, k, j, d, st, tg)
        if t is None: continue
        t["opp"] = K.usd(K.walk(B, k, j, -d, t["e"] + d * t["risk"], 2 * t["e"] - tg if tg else None)); T.append(t)
    return T


def close_push(thr, raw):                                              # s-tod T5: the day is up / down 1% at 15:50 -> go with it to 16:00, stop beyond the last half hour
    T = []
    for k in range(14, ND):
        o = B.O[k, 0]; mv = (B.C[k, 75] - o) / (o - (OFF[k] if raw else 0))
        if abs(mv) >= thr:
            d = 1 if mv > 0 else -1; e = B.O[k, 76]; a = .1 * m.atr[k]; st = min(B.L[k, 70:76].min() - .25, e - a) if d == 1 else max(B.H[k, 70:76].max() + .25, e + a); r = {}
            for s, sp in ((d, st), (-d, 2 * e - st)):
                hit = next((x for x in (76, 77) if (s == 1 and B.L[k, x] <= sp) or (s == -1 and B.H[k, x] >= sp)), None); px = B.C[k, 77] if hit is None else (min(B.O[k, hit], sp) if s == 1 else max(B.O[k, hit], sp))
                r[s] = dict(k=k, j=75, d=s, e=e, x=px, why="TIME" if hit is None else "STOP", jx=77, risk=abs(e - sp), pts=(px - e) * s, mae=0.)
            r[d]["opp"] = K.usd(r[-d]); T.append(r[d])
    return T


for nm, f in (("Gap fade, full fill", lambda r: run(gap(1., r))), ("Gap fade, half fill", lambda r: run(gap(.5, r))), ("1% day push into the close", lambda r: close_push(.01, r))):
    for raw in (False, True):
        T = f(raw); v = [K.usd(t) for t in T]; q = K.table(B, T, v); s = SC.standard(B, T, v, 200); key = nm + (" (real prices)" if raw else " (old, adjusted)")
        out[key] = dict(trades=q["all"]["n"], wk=q["all"]["wk"], net21=q["2021-25"]["net"], pf21=q["2021-25"]["pf"], net26=q["2026"]["net"], t=s["t"], p=s["p_twin"], passes=s["pass"]); print(key, out[key])

# old rules that made money after costs in 2021-25 AND in 2026 as a whole, and what stopped them (stored results; "later" = the honest time test, 12-26 re-score in research/wave26/s-book/donor.json)
g = json.load(open(os.path.join(K.ROOT, "research/foundry/s-gatecheck/rescore.json")))["rows"]; dn = json.load(open(os.path.join(K.ROOT, "research/wave26/s-book/donor.json")))["rules"]; lb = {(r["lane"], r["id"]): r for r in json.load(open(os.path.join(K.ROOT, "research/foundry/leaderboard.json")))["misses"]}
L = []
for r in g:
    n = [(p.get("net") or 0) for p in (r["periods"] or [])]; b = lb.get((r["lane"], r["id"]), {})
    if len(n) >= 3 and n[0] > 0 and sum(n[1:]) > 0:
        key = next((k for k in dn if k.split("/")[0] == r["lane"] and (r["id"] == k.split("/")[1] or r["id"].startswith(k.split("/")[1] + "-"))), None)
        L.append(dict(lane=r["lane"], id=r["id"], name=r["name"][:60], net21=n[0], net26=round(sum(n[1:])), failed=[f for f in r["failed"]], side=b.get("placebo_p_side"), time_both=b.get("placebo_p_time"), time_later=dn[key]["after"]["p"] if key else None))
out["made_money_both"] = L; out["scored"] = len(g)
print(len(g), "old rules,", len(L), "made money in 2021-25 and in 2026")
for x in sorted(L, key=lambda x: len(x["failed"])): print(x)
json.dump(out, open(os.path.join(K.HERE, "past.json"), "w"), indent=1, default=float)
