"""k-papers-40: what can a trader with no edge take out of the Builder 50K? Rules: research/lit/mffu_rules.json. python -X utf8 check_prop_coinflip.py
Ceiling: fair game, so passes <= 2000/(2000+3000) and money out of the funded stage <= the $2,000 it can lose."""
import numpy as np
print("ceiling an account, before trading costs: $", round(.4*2000*.8-91.8))
rng = np.random.default_rng(7); M = 40000
def run(sd, cost, days=250):
    b = np.zeros(M); fl = np.full(M, -2000.); st = np.zeros(M, int); npay = np.zeros(M, int); out = np.zeros(M); dd = np.zeros(M, int); best = np.zeros(M); cyc = np.zeros(M)
    for _ in range(days):
        on = st < 2; r = np.where(on, np.maximum(rng.normal(0, sd, M)-cost, -1000), 0); b += r; dead = on & (b <= fl); st[dead] = 2
        ps = (st == 0) & (b >= 3000); fu = (st == 1); dd[fu] += 1; best = np.where(fu, np.maximum(best, r), best); cyc += np.where(fu, r, 0)
        fl = np.where(on, np.maximum(fl, np.minimum(b-2000, 100)), fl)
        pay = fu & (b >= 2600) & (dd >= 2) & (best <= .5*cyc); w = np.where(pay, np.minimum(b-2100, 2000), 0); out += .8*w; b -= w; npay += pay; fl = np.where(pay, 100, fl); dd[pay] = 0; best[pay] = 0; cyc[pay] = 0; st[npay >= 5] = 2
        b = np.where(ps, 0, b); fl = np.where(ps, -2000., fl); st[ps] = 1; dd[ps] = 0; best[ps] = 0; cyc[ps] = 0
        passed[ps] = True
    return out
for sd in (300, 600, 1000):
    for c in (0, 23, 46):
        passed = np.zeros(M, bool); o = run(sd, c); print(f"day swing ${sd}, costs ${c} a day: pass {passed.mean():.0%}, paid at least once {(o>0).mean():.0%}, net an account ${o.mean()-91.8:+.0f}, lose the fee {(o<91.8).mean():.0%}")
