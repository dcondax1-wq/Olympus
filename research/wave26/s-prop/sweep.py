"""s-prop rule sweep (PREREG 5): every eval size x funded size, give-up rule and payout rule, on the same paths. Writes sweep_<bot>.json.
    python -X utf8 sweep.py [both|atlas|lit] [plan,plan]"""
import json, os, sys
import numpy as np
import sim as S

bot, plans = (sys.argv[1] if len(sys.argv) > 1 else "atlas"), (sys.argv[2].split(",") if len(sys.argv) > 2 else list(S.PLANS))
LV = ["Z", "O", "H1", "H2", "M10", "M25", "M50", "S", "R"]
t, s = S.load_both(1, 1) if bot == "both" else S.load(bot)
L, n = S.pools(t, s)
N1 = 8000                                   # sweep; winners are re-run at 50,000
I = {k: S.paths(L[k], n, N=N1) for k in LV}
SIZES = [("room", f) for f in (.1, .2, .3, .4, .6)] + [("fix", f) for f in (.05, .1, .15, .25, .4)]


def kw(plan, e=None, f=None, **x):
    m = S.PLANS[plan][1]
    d = {}
    for tag, v in (("e", e), ("f", f)):
        if v:
            d.update({tag + "k": 0, tag + "f": v[1]} if v[0] == "room" else {tag + "k": 1, tag + "usd": v[1] * m})
    return {**d, **x}


def row(plan, name, k):
    out = {"plan": plan, "rule": name, "kw": {a: float(b) for a, b in k.items()}}
    for lv in LV:
        q = S.summ(S.go(plan, L[lv], I[lv], S.policy(plan, **k)))
        out[lv] = {x: q[x] for x in ("usd_month", "se", "med_month", "back_per_fee", "evals_year", "pass_pct", "first_pay_pct", "losing_pct", "hole_p90")}
    return out


def main():
    rows = []
    for p in plans:
        P = dict(zip(S.PCOL, S.PLANS[p]))
        m = P["mll"]
        rows.append(row(p, "LIVE", {"live": True}))
        for e in SIZES:
            for f in SIZES:
                rows.append(row(p, f"eval {e[0]} {e[1]:.2f} | funded {f[0]} {f[1]:.2f}", kw(p, e, f)))
        for q in (.1, .2, .3, .5):
            rows.append(row(p, f"give up under {q:.0%} room", {"live": True, "quit_room": q * m}))
        for q in (40, 80):
            rows.append(row(p, f"give up after {q} sessions", {"live": True, "quit_days": q}))
        if P["rapid"]:
            for c in (0, .25, 1.0):
                rows.append(row(p, f"keep {c:.0%} over the buffer", {"live": True, "cushion": c * m}))
        else:
            lo, hi = P["buffer"] + P["pmin"], P["buffer"] + P["pmax"]
            for nm, a, b in (("always at the minimum", lo, lo), ("always the maximum", hi, hi), ("half the maximum", P["buffer"] + P["pmax"] / 2, P["buffer"] + P["pmax"] / 2)):
                rows.append(row(p, "payout " + nm, {"live": True, "ask1": a, "ask2": b}))
        json.dump(rows, open(os.path.join(S.HERE, f"sweep_{bot}_{'_'.join(plans)}.json"), "w"))
        print(p, "done", flush=True)


if __name__ == "__main__":
    main()
