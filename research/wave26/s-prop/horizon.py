"""Does the solver's own number hold in the exact replay once the slot runs for ten years? And what does a slot make in year 1 against later years?"""
import json, os
import numpy as np
import sim as S
out = []
for p, bot in (("R25", "atlas"), ("B50", "both"), ("B25", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load(); L, n = S.pools(t, s)
    for l in ("O", "M25"):
        z = np.load(f"/tmp/policy_{bot}_{p}_{l}.npz"); tab = {k: z[k] for k in ("e", "f", "p", "acts")}; tab["G"] = S.PLANS[p][1] / 20.0
        r = {"plan": p, "trades": bot, "level": l, "solver_says": round(float(z["g"]) * 21)}
        for D in (252, 1260, 2520):
            I = S.paths(L[l], n, N=4000, D=D)
            r[f"solved_{D}"] = round(float(S.go(p, L[l], I, tab=tab)[:, 0].mean() / D * 21)); r[f"live_{D}"] = round(float(S.go(p, L[l], I)[:, 0].mean() / D * 21))
        out.append(r); print(r, flush=True)
json.dump(out, open(os.path.join(S.HERE, "horizon.json"), "w"), indent=1)
