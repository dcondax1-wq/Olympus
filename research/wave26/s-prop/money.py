"""The table he can use: $ back per $ of fees by plan and edge; the edge each plan needs; when to stop buying; payout timing under the new sizes."""
import json, os
import numpy as np
import sim as S
t, s = S.load(); L, n = S.pools(t, s); base = L["O"][0]
L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None)          # worse than old: 2021-25 with $5 a micro worse fills
L["Y26"] = (base, 1.0, None)
LV = ["W", "Z", "O", "M10", "M25", "M50", "Y26"]
def m(p): return S.PLANS[p][1]
RULE = {"B25": dict(ek=1, eusd=250, fk=1, fusd=150), "B50": dict(ek=1, eusd=500, fk=1, fusd=300),
        "R25": dict(ek=1, eusd=100, fk=0, ff=.4), "R50": dict(ek=1, eusd=200, fk=0, ff=.4)}
N = 40000
I = {k: S.paths(L[k], n, N=N) for k in LV}
out = {"slots": [], "tickets": [], "edge": [], "payout": [], "stop": []}
for p in S.PLANS:
    for nm, k in (("live", dict(live=True)), ("fixed $", RULE[p])):
        for lv in LV:
            a = S.summ(S.go(p, L[lv], I[lv], S.policy(p, **k)))
            o = S.go(p, L[lv], I[lv], S.policy(p, one_ticket=1, **k))
            b = S.summ(o)
            out["slots"].append({"plan": p, "rule": nm, "level": lv, **a})
            out["tickets"].append({"plan": p, "rule": nm, "level": lv, "ev": round(float(o[:, 0].mean()), 1), "back": b["back_per_fee"], "pass": b["pass_pct"], "days_pass": b["days_pass"], "paid": b["first_pay_pct"], "days_paid": b["days_first_pay"],
                                   "if_paid": round(float(o[o[:, 1] > 0, 1].mean())) if (o[:, 1] > 0).any() else 0})
    x = [q for q in out["slots"] if q["plan"] == p]
    for nm in ("live", "fixed $"):
        print(p, nm, *[f"{q['level']}: ${q['usd_month']:.0f}/mo x{q['back_per_fee']:.2f} lose {q['losing_pct']:.0f}% |" for q in x if q["rule"] == nm], flush=True)
        print("   ticket", *[f"{q['level']}: EV {q['ev']:.0f} pass {q['pass']:.0f}% paid {q['paid']:.0f}% ${q['if_paid']} |" for q in out["tickets"] if q["plan"] == p and q["rule"] == nm])
# break-even edge: 2021-25 trades moved up or down by a constant
x = t[t.day <= "2025-12-31"]; mean_r = float((x.usd / x.su).mean())
Io = S.paths(L["O"], n, N=15000)
for p in S.PLANS:
    for nm, k in (("live", dict(live=True)), ("fixed $", RULE[p])):
        pts = []
        for r in (-.15, -.1, -.05, 0, .05, .1, .15, .2, .3, .4):
            lv = (S.pack(t, s, "2021-10-18", "2026-12-22", shift=mean_r - r), 0.0, None)
            pts.append((r, float(S.go(p, lv, Io, S.policy(p, **k))[:, 0].mean() / 12)))
        be = next((a[0] + (b[0] - a[0]) * (0 - a[1]) / (b[1] - a[1]) for a, b in zip(pts, pts[1:]) if a[1] <= 0 < b[1]), None)
        out["edge"].append({"plan": p, "rule": nm, "break_even_r": None if be is None else round(be, 3), "points": [(a, round(b)) for a, b in pts]})
        print(p, nm, "break-even average trade", be, [(a, round(b)) for a, b in pts], flush=True)
# payout timing with the new sizes
for p in ("B25", "B50"):
    P = dict(zip(S.PCOL, S.PLANS[p])); lo, hi = P["buffer"] + P["pmin"], P["buffer"] + P["pmax"]
    for nm, a1, a2 in (("minimum every time", lo, lo), ("first small then max", lo, hi), ("max every time", hi, hi)):
        r = {"plan": p, "rule": nm}
        for lv in LV:
            q = S.summ(S.go(p, L[lv], I[lv], S.policy(p, ask1=a1, ask2=a2, **RULE[p]))); r[lv] = (q["usd_month"], q["first_pay_pct"], q["days_first_pay"], q["losing_pct"])
        out["payout"].append(r); print(r, flush=True)
json.dump(out, open(os.path.join(S.HERE, "money.json"), "w"), indent=1)
