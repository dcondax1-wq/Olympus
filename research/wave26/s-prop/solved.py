"""Solved policies: solve on one edge level, judge on the others with the exact simulator. Writes solved_<plan>.json + policy_<plan>_<level>.npz."""
import json, os, sys, time
import numpy as np
import sim as S, dp
plan, fits = sys.argv[1], sys.argv[2].split(",")
LV = ["Z", "O", "H1", "H2", "M10", "M25", "M50", "S", "R"]
bot = sys.argv[3] if len(sys.argv) > 3 else 'atlas'
t, s = S.load_both(1, 1) if bot == 'both' else S.load(); L, n = S.pools(t, s); L["Y26"] = (L["O"][0], 1.0, None)
rows = []
for k in fits:
    t0 = time.time()
    g0 = {"O": 1.0, "M25": 6.0 if plan[1] == "2" else 14.0, "Y26": 20.0 if plan[1] == "2" else 45.0}[k] * (1 if plan[0] == "B" else {"O": 1, "M25": .8, "Y26": 3.5}[k])
    tab = dp.solve(plan, L[k], n, verbose=True, g0=g0)
    r = {"plan": plan, "solved_on": k, "grid_usd_month": round(tab["g"] * 21, 1)}
    for lv in LV:
        q = S.summ(S.go(plan, L[lv], S.paths(L[lv], n, N=15000), tab=tab))
        r[lv] = {x: q[x] for x in ("usd_month", "back_per_fee", "evals_year", "pass_pct", "losing_pct", "hole_p90")}
    print(plan, k, {lv: r[lv]["usd_month"] for lv in LV}, round(time.time() - t0, 1), flush=True)
    rows.append(r)
    np.savez_compressed(os.path.join("/tmp", f"policy_{bot}_{plan}_{k}.npz"), **{a: tab[a] for a in ("e", "f", "p", "Ve", "Vf", "Vp", "acts")}, g=tab["g"])
    json.dump(rows, open(os.path.join(S.HERE, f"solved_{bot}_{plan}.json"), "w"))
