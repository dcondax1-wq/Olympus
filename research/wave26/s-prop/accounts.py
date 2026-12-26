"""How many accounts, all together or taking turns, and how much cash the plan needs. Fixed-$ rules (eval 25%, funded 15% of the max loss)."""
import json, os
import numpy as np
import sim as S
t, s = S.load(); L, n = S.pools(t, s)
RULE = lambda p: dict(ek=1, eusd=.25 * S.PLANS[p][1], fk=1, fusd=.15 * S.PLANS[p][1])
out = []
N = 15000
for lv in ("O", "M10", "M25", "Y26"):
    lvl = (L["O"][0], 1.0, None) if lv == "Y26" else L[lv]
    I = S.paths(lvl, n, N=N)
    for name, plans in (("1 x 50K", ["B50"]), ("2 x 25K", ["B25"] * 2), ("50K + 25K", ["B50", "B25"]), ("50K + 2 x 25K", ["B50", "B25", "B25"])):
        k = len(plans)
        for how in (["together"] if k == 1 else ["together", "in turns", "a month apart"]):
            tot, paid, months = 0.0, 0.0, 0.0
            for i, p in enumerate(plans):
                x = dict(RULE(p))
                if how == "in turns":
                    x.update(turn_n=k, turn_i=i)
                if how == "a month apart":
                    x.update(start_day=21 * i)
                o, eq = S.go(p, lvl, I, S.policy(p, **x), eq=True)
                if how == "a month apart" and i:
                    eq[:, :21 * i] = 0.0                               # not bought yet
                tot, paid = tot + eq, paid + o[:, 1]
            net = tot[:, -1]
            low = np.minimum(tot.min(1), 0)
            m = tot[:, 20::21]
            up = np.diff(np.c_[np.zeros(N), m], axis=1) > 0
            r = {"level": lv, "accounts": name, "how": how, "usd_month": round(float(net.mean() / 12)), "median_month": round(float(np.median(net) / 12)), "losing_year": round(100 * float((net < 0).mean()), 1),
                 "worst10_year": round(float(np.quantile(net, .1))), "cash_need_50": round(float(-np.quantile(low, .5))), "cash_need_90": round(float(-np.quantile(low, .1))), "months_up": round(100 * float(up.mean()))}
            out.append(r); print(r, flush=True)
json.dump(out, open(os.path.join(S.HERE, "accounts.json"), "w"), indent=1)
