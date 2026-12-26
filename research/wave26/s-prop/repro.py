"""Checks: (1) foundry s-funded's own simulator, trade by trade on the same paths; (2) its published plain-ATLAS rows."""
import os, sys
import numpy as np
import sim as S
sys.path.insert(0, os.path.join(S.ROOT, "research/foundry/s-funded/sprop"))
import mffu_sim as M
t, s = S.load(); L, n = S.pools(t, s); base = L["O"][0]; ptr, T = base
for nm, w in (("all years", (n[1]+n[2])/sum(n)), ("2026", 1.0)):
    lv = (base, w, None)
    for pl, usd in (("B25", 250), ("B50", 500), ("R25", 250)):
        ev, fu, _ = M.CHAINS[pl]
        P = np.array(S.PLANS[pl], float)
        k = dict(ek=1, eusd=usd, fk=1, fusd=usd, one_ticket=1, quit_room=-1e9, gap=2, loose=1)
        I = S.paths(lv, n, N=1500, D=187)
        for sf in (0, 1):
            a = S.go(pl, lv, I[:, :126] if sf else I, S.policy(pl, start_funded=sf, **k))
            theirs = []
            for row in I:
                it = iter([[(q * u, q * m) for q, u, m in ((min(P[4], max(1, usd // x[0])), x[1], x[2]) for x in T[ptr[i]:ptr[i+1]])] for i in row])
                r = M.run_chain(it, None if sf else ev, fu, eval_days=186, fund_days=126 if sf else 0) if sf else None
                if not sf:
                    f = M.Acct(ev); res = 0
                    for d, x in enumerate(it):
                        f.day(x)
                        if f.blown: res = 2; break
                        if f.passed(): res = 1; break
                    theirs.append((res, d + 1 if res else 0))
                else:
                    theirs.append((r["owner_usd"], r["first_pay_day"] or 0))
            th = np.array(theirs, float)
            mine = a[:, [5, 6]] if not sf else a[:, [1, 4]]
            print(nm, pl, "funded" if sf else "eval", "same path result", round(float((np.abs(mine - th).max(1) < 0.01).mean()) * 100, 2), "% | mine", (mine[:, 1] > 0).mean().round(3), "theirs", (th[:, 1] > 0).mean().round(3), mine.mean(0).round(2), th.mean(0).round(2))
    I = S.paths(lv, n, D=126)
    for pl, usd in (("B25", 250), ("B50", 500), ("R25", 250)):
        f = S.summ(S.go(pl, lv, I, S.policy(pl, start_funded=1, ek=1, eusd=usd, fk=1, fusd=usd, quit_room=-1e9, one_ticket=1, loose=1)), 126)
        print(nm, pl, "funded from $0: first payout", f["first_pay_pct"], "%, median session", f["days_first_pay"], ", $", f["usd_month"], "a month")
