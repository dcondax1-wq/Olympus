"""AFTER the first read of BEFORE (a lead, not a test): the three live legs month by month, with the ladder's own lean (Aug 10 - Sep 4 check) taken out. -> before_months.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from before import *
rows, _ = tables(("2026-03-01", "2026-07-30")); lean = {"GOLD": .72, "SILVER": -.56}; legs = [("GOLD", "am", -1), ("GOLD", "pm_bp", 1), ("SILVER", "pm_bp", 1)]; o = {}
for name, fix in (("as read", 0), ("lean taken out", 1)):
    v = [(r["d"], (r["m"], k), s * (r[k] + (fix * lean[r["m"]] if k == "pm_bp" else 0))) for m, k, s in legs for r in rows if r["m"] == m and r.get(k) is not None]
    sd = {l: np.std([x for _, a, x in v if a == l], ddof=1) for l in {a for _, a, _ in v}}
    for lab, a, b in (("all, Mar 25 - Jul 30", "2026-03", "2026-08"), ("Mar - Jun", "2026-03", "2026-07"), ("April", "2026-04", "2026-05"), ("May", "2026-05", "2026-06"), ("June", "2026-06", "2026-07"), ("July", "2026-07", "2026-08")):
        w = [x for x in v if a <= x[0] < b]; day = collections.defaultdict(float)
        for d, l, x in w: day[d] += x / sd[l]
        o[f"{name}: {lab}"] = dict(leg_days=len(w), right=sum(x > 0 for *_, x in w), share=round(float(np.mean([x > 0 for *_, x in w])), 3), day_t=T(list(day.values())).get("t"), days=len(day))
for lab, a, b in (("Mar - Jun", "2026-03", "2026-07"), ("July", "2026-07", "2026-08")): w = [x for x in tables(("2026-03-01", "2026-07-30"))[1] if a <= x[0] < b]; o[f"evening bets at the ladder's ask: {lab}"] = dict(bets=len(w), won=sum(bool(x[3]) for x in w), ask=round(float(np.mean([x[2] for x in w])), 3))
json.dump(o, open(HERE + "/before_months.json", "w"), indent=1)
for k, x in o.items(): print(k, x)
