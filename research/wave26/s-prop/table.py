"""The table for the report: the bot's own sizes on every plan, 50,000 paths of a year per edge level; plus the payout question, paired on the same paths."""
import json, os
import numpy as np
import sim as S
LV = ["W", "Z", "O", "M10", "M25", "M50", "H1", "H2", "Y26"]; N = 50000
out = {"table": [], "payout": []}
for p, bot in (("B50", "both"), ("B50", "atlas"), ("B25", "atlas"), ("R25", "atlas"), ("R50", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load(); L, n = S.pools(t, s)
    L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None); L["Y26"] = (L["O"][0], 1.0, None)
    P = dict(zip(S.PCOL, S.PLANS[p]))
    for l in LV:
        I = S.paths(L[l], n, N=N)
        x = S.go(p, L[l], I); a = S.summ(x)
        y = S.go(p, L[l], I, S.policy(p, live=True, one_ticket=1))
        r = {"plan": p, "trades": bot, "level": l, **a, "ticket_net": round(float(y[:, 0].mean())), "ticket_pass": round(100 * float((y[:, 5] == 1).mean())), "ticket_paid": round(100 * float((y[:, 1] > 0).mean()))}
        out["table"].append(r)
        print(p, bot, l, {k: r[k] for k in ("usd_month", "med_month", "back_per_fee", "fees_year", "evals_year", "ticket_pass", "days_pass", "ticket_paid", "first_pay_pct", "days_first_pay", "losing_pct", "hole_p90", "ticket_net")}, flush=True)
        if p[0] == "B" and l in ("Z", "O", "M25", "H1", "H2"):
            lo, mid, hi = P["buffer"] + P["pmin"], P["buffer"] + P["pmax"] / 2, P["buffer"] + P["pmax"]
            for nm, a1, a2 in (("smallest every time", lo, lo), ("half the maximum", mid, mid), ("the maximum every time", hi, hi)):
                d = (S.go(p, L[l], I, S.policy(p, live=True, ask1=a1, ask2=a2))[:, 0] - x[:, 0]) / 12
                out["payout"].append({"plan": p, "trades": bot, "level": l, "rule": nm, "diff_month": round(float(d.mean()), 2), "se": round(float(d.std() / N ** .5), 2)})
for q in out["payout"]: print(q["plan"], q["trades"], q["level"], q["rule"], q["diff_month"], "+-", q["se"])
json.dump(out, open(os.path.join(S.HERE, "table.json"), "w"), indent=1)
