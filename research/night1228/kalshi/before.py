"""L1: did the K8 clock exist BEFORE the friend's days? Read from Kalshi's daily gold / silver ladder, Mar 25 - Jul 30 2026. -> before.json, before_days.csv"""
import json, csv, sys, os, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
R = {}
for l in open(f"{K}/before.jsonl"):
    j = json.loads(l)
    if "c" in j: R[(("GOLD" if "GOLD" in j["s"] else "SILVER"), j["d"])] = dict(j, c={float(k): {int(t): v for t, v in c.items()} for k, c in j["c"].items()})
def q(c, ts, back=900):                                      # last quote at or before ts, at most 15 minutes old
    k = [x for x in c if ts - back <= x <= ts]
    if not k: return None
    b, a = c[max(k)][:2]
    return None if a is None else (b or 0.0, a)
def level(C, ts):                                            # price of the metal read from the two strikes around it
    M = {}
    for x, c in C.items():
        v = q(c, ts)
        if v and v[1] - v[0] <= .1001: M[x] = (v[0] + v[1]) / 2
    up, dn = [x for x, m in M.items() if m >= .5], [x for x, m in M.items() if m < .5]
    if not up or not dn or max(up) >= min(dn): return None
    a, b = max(up), min(dn); ma, mb = M[a], M[b]
    if not (.03 <= mb and ma <= .97): return None
    da, db = ND.inv_cdf(ma), ND.inv_cdf(mb); return a + (b - a) * da / (da - db) if da != db else None
def dmid(C, ts):                                             # mean change over the quarter hour of strikes at 20-80c, in cents
    v = []
    for c in C.values():
        x, y = q(c, ts), q(c, ts + 900)
        if x and y and x[1] - x[0] <= .1001 and y[1] - y[0] <= .1001 and .2 <= sum(x) / 2 <= .8: v.append(50 * (sum(y) - sum(x)))
    return float(np.mean(v)) if v else None
def T(x, sign=1):
    x = np.array(x, float) * sign; n = len(x)
    if n < 5: return dict(n=n)
    t = float(x.mean() / (x.std(ddof=1) / n ** .5)); return dict(n=n, mean=round(float(x.mean()), 3), t=round(t, 2), p_one_sided=round(1 - ND.cdf(t), 4), right=round(float((x > 0).mean()), 3), median=round(float(np.median(x)), 3))
def tables(days):
    rows, bet = [], []
    for (m, d), j in sorted(R.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if not days[0] <= d <= days[1]: continue
        D0 = D.date.fromisoformat(d); et = lambda h, mi: int(D.datetime(D0.year, D0.month, D0.day, h, mi, tzinfo=ET).timestamp()); C = j["c"]; r = dict(d=d, m=m)
        r["am"] = dmid(C, j["am"]); x = level(C, et(16, 45)); ev = float(j["ev"]); r["lvl"] = x; r["ev"] = ev; r["pm_bp"] = 1e4 * (ev / x - 1) if x else None
        a, b = level(C, et(16, 0)), level(C, et(16, 15)); r["s16_bp"] = 1e4 * (b / a - 1) if a and b else None
        for h in range(5, 16):
            for mi in (0, 15, 30, 45): r[f"{h:02d}:{mi:02d}"] = dmid(C, et(h, mi))
        best = None
        for k, c in C.items():
            v = q(c, et(16, 46), 60)
            if v and .3 <= v[1] <= .7 and v[1] - v[0] <= .1001 and (best is None or abs(sum(v) / 2 - .5) < best[0]): best = (abs(sum(v) / 2 - .5), v[1], ev > k, sum(v) / 2)
        if best: bet.append((d, m, best[1], best[2], best[3]))
        rows.append(r)
    return rows, bet
def summary(days):
    rows, bet = tables(days); g = lambda m, k: [r[k] for r in rows if r["m"] == m and r.get(k) is not None]; o = dict(metal_days=len(rows), days=len({r["d"] for r in rows}))
    o["gold 05:15 DOWN (cents on the ladder)"] = T(g("GOLD", "am"), -1); o["silver 05:15 DOWN (cents)"] = T(g("SILVER", "am"), -1)
    o["gold 16:45 UP (bp)"] = T(g("GOLD", "pm_bp")); o["silver 16:45 UP (bp)"] = T(g("SILVER", "pm_bp")); o["silver 16:00 DOWN (bp)"] = T(g("SILVER", "s16_bp"), -1); o["gold 16:00 DOWN (bp)"] = T(g("GOLD", "s16_bp"), -1)
    legs = [("GOLD", "am", -1), ("GOLD", "pm_bp", 1), ("SILVER", "pm_bp", 1)]; day = collections.defaultdict(float)
    for m, k, s in legs:
        v = g(m, k); sd = np.std(v, ddof=1) if len(v) > 4 else 1
        for r in rows:
            if r["m"] == m and r.get(k) is not None: day[r["d"]] += s * r[k] / sd
    o["THREE LIVE LEGS, one number a day"] = T(list(day.values())); e = collections.defaultdict(float)
    o["win count of the three legs"] = (lambda x: dict(n=len(x), right=round(float(np.mean(x)), 4)))([s * r[k] > 0 for m, k, s in legs for r in rows if r["m"] == m and r.get(k) is not None])
    o["evening bet at the ask, strike nearest 50c, held to 5 PM"] = stat([(d, p, w) for d, _, p, w, _ in bet]); o["the same: payout minus middle price, cents"] = T([100 * (w - m) for *_, w, m in bet])
    C = {}
    for m in ("GOLD", "SILVER"):
        for h in range(5, 16):
            for mi in (0, 15, 30, 45): x = T(g(m, f"{h:02d}:{mi:02d}")); C[f"{m} {h:02d}:{mi:02d}"] = x.get("t")
    o["control: t of every quarter hour 05:00-15:45 (up = +)"] = C; return o, rows
def check(days):                                             # can the ladder be trusted? days where the 15-minute market gives the true numbers
    rows, _ = tables(days); T15 = {(m["s"], m["d"], m["h"]): m for m in markets(["GOLD", "SILVER"])}; o = {}
    for m in ("GOLD", "SILVER"):
        e = [1e4 * (r["lvl"] / T15[(m, r["d"], "16:45")]["fs"] - 1) for r in rows if r["m"] == m and r["lvl"] and (m, r["d"], "16:45") in T15]
        o[f"{m}: ladder price at 16:45 minus the 15-minute market's start price, bp"] = dict(n=len(e), middle=round(float(np.median(e)), 2), typical_error=round(float(np.median(np.abs(e))), 2), worst=round(float(np.max(np.abs(e))), 2)) if e else None
        a = [(r["am"], 1e4 * (x["ev"] / x["fs"] - 1), x["up"]) for r in rows if r["m"] == m and r["am"] is not None and (x := T15.get((m, r["d"], "05:15")))]
        if len(a) > 5: o[f"{m}: 05:15-05:30 change on the ladder against the real one"] = dict(n=len(a), correlation=round(float(np.corrcoef([x[0] for x in a], [x[1] for x in a])[0, 1]), 3), same_direction=round(float(np.mean([(x[0] > 0) == x[2] for x in a])), 3), cents_per_bp=round(float(np.polyfit([x[1] for x in a], [x[0] for x in a], 1)[0]), 3))
    return o
if __name__ == "__main__":
    o, rows = summary(("2026-03-01", "2026-07-30")); o["method check, Aug 10 - Sep 4"] = check(("2026-08-10", "2026-09-04")); json.dump(o, open(HERE + "/before.json", "w"), indent=1)
    with open(HERE + "/before_days.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["day", "metal", "0515_change_cents", "price_at_1645", "settle_1700", "move_1645_1700_bp", "move_1600_1615_bp"])
        for r in rows: w.writerow([r["d"], r["m"], *[None if r[k] is None else round(r[k], 3) for k in ("am", "lvl", "ev", "pm_bp", "s16_bp")]])
    for k, v in o.items(): print(k, v)
