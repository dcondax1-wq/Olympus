"""step 10: what the best rule would do to an eval and to a first payout. Own model, MFFU Builder rules (docs/ACCOUNT_RULES.md), the real trades of
each rule in blocks of 5 days. One micro is the smallest order: a setup that does not fit is skipped. Odds describe these past days, not the future."""
import json, pickle
from multiprocessing import Pool
from step1_rules import *
AC = {"50K": dict(dd=2000, tgt=3000, day=1000, cap=40, pay=2600, price=91.80), "25K": dict(dd=1000, tgt=1500, day=600, cap=20, pay=1350, price=63)}
SPL = {"2021-25": ("2021-10-18", "2025-12-31"), "2026": ("2026-01-01", "2026-12-17"), "Jul-Dec 2026": ("2026-07-01", "2026-12-17")}
H, N = 126, 2000
def lists():
    X = pickle.load(open(os.path.join(CACHE, "X.pkl"), "rb")); o = {}
    o["ATLAS"] = [(q["day"], q["t0"], q["risk"], q["usd"] - 4 * .5) for q in X]                    # 4 ticks more a round trip, the lane that measured fills
    for nm in ("C1_IBX", "C7_O5", "C5_PO3"):
        o[nm] = [(ds(t["d"]), int(m.T[t["e"]]), t["risk"], t["usd1"]) for t in run(m, signals(m, R[nm])) if nm != "C5_PO3" or t["risk"] <= 125]
    o["ATLAS+IBX"] = o["ATLAS"] + o["C1_IBX"]
    return o
def sim(days, path, a, frac, mx=2):
    bal = peak = 0.0; funded = False; tp = None; n_cyc = 0; best = 0.0; skipped = setups = 0
    for k, i in enumerate(path):
        fl = min(peak - a["dd"], 100); dp = 0.0; n = 0
        for _, risk, u in days[i]:
            room = bal + dp - fl; su = risk * 2 + FEE + 2
            if dp <= -a["day"] or n >= mx or room < 100: break
            setups += 1; q = min(a["cap"], int(frac * room / su), int((room - 1) / su))
            if q < 1: skipped += 1; continue
            if not funded: q = min(q, max(1, math.ceil((a["tgt"] - bal - dp) / (1.9 * su))))
            dp += q * u; n += 1
        bal += dp; best = max(best, dp); n_cyc += n > 0
        if bal <= fl: return tp, None, k, skipped, setups
        peak = max(peak, bal)
        if not funded and bal >= a["tgt"]: funded, tp, bal, peak, best, n_cyc = True, k, 0.0, 0.0, 0.0, 0; continue
        if bal - min(peak - a["dd"], 100) < 100: return tp, None, k, skipped, setups
        if funded and bal >= a["pay"] and n_cyc >= 2 and best <= .5 * bal: return tp, k, None, skipped, setups
    return tp, None, None, skipped, setups
def job(z):
    nm, sp, ac, fr, L = z; a0, z0 = SPL[sp]; D = {ds(m.days[k]): [] for k in m.rt if a0 <= ds(m.days[k]) <= z0 and not ("2026-10-14" <= ds(m.days[k]) <= "2026-10-25")}
    for d, t, r, u in L:
        if d in D: D[d].append((t, r, u))
    D = [sorted(v) for v in D.values()]; rng = np.random.default_rng(7); r = []
    for _ in range(N):
        st = rng.integers(0, len(D), H // 5 + 1); r.append(sim(D, ((st[:, None] + np.arange(5)).ravel()[:H]) % len(D), AC[ac], fr))
    ps = [x[0] for x in r if x[0] is not None]; py = [x[1] for x in r if x[1] is not None]; b = [x for x in r if x[2] is not None]
    return "|".join((nm, sp, ac, str(fr))), {"pass": round(100 * len(ps) / N, 1), "days_to_pass": int(np.median(ps)) + 1 if ps else None, "first_payout": round(100 * len(py) / N, 1), "days_to_payout": int(np.median(py)) + 1 if py else None,
        "blown": round(100 * len(b) / N, 1), "setups_too_big": round(100 * sum(x[3] for x in r) / max(1, sum(x[4] for x in r)))}
if __name__ == "__main__":
    LS = lists(); J = [(nm, sp, ac, fr, LS[nm]) for nm in LS for sp in SPL for ac in AC for fr in (.2, .4)]
    with Pool(4) as p: out = dict(p.map(job, J, chunksize=1))
    for k, v in out.items(): print(k, list(v.values()))
    json.dump(out, open("step10.json", "w"), indent=1)
