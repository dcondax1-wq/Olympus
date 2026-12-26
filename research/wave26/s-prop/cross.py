"""Solved play against the bot's own sizes over FIVE years, on edge levels it was not solved for. $ a month; and losing share."""
import json, os
import numpy as np
import sim as S
out = []
for p, bot in (("B50", "both"), ("B25", "atlas"), ("R25", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load(); L, n = S.pools(t, s)
    L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None)
    for f in ("live", "O", "M25"):
        tab = None
        if f != "live":
            z = np.load(f"/tmp/policy_{bot}_{p}_{f}.npz"); tab = {k: z[k] for k in ("e", "f", "p", "acts")}; tab["G"] = S.PLANS[p][1] / 20.0
        r = {"plan": p, "play": f if f == "live" else "solved on " + f}
        for l in ("W", "Z", "O", "M10", "M25", "H1", "H2"):
            o = S.go(p, L[l], S.paths(L[l], n, N=6000, D=1260), tab=tab); r[l] = (round(float(o[:, 0].mean() / 60)), round(100 * float((o[:, 0] < 0).mean())), round(float(-np.quantile(o[:, 7], .1))))
        out.append(r); print(r, flush=True)
json.dump(out, open(os.path.join(S.HERE, "cross.json"), "w"), indent=1)
