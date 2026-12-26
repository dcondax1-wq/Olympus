"""(a) $ per eval bought (no hurry) against $ per month (one slot, always busy) for each flat size; (b) the ATLAS funded 25K, neighbours of $150.
Post hoc: finer steps around the registered grid, to see a plateau, not to pick a new size."""
import json, os
import numpy as np
import sim as S
t, s = S.load(); L, n = S.pools(t, s); L["Y26"] = (L["O"][0], 1.0, None)
LV = ["Z", "O", "M10", "M25", "Y26"]; N = 8000
out = {"ticket": [], "funded": []}
I = {k: S.paths(L[k], n, N=N, D=504) for k in LV}
for p in ("B25", "B50"):
    m = S.PLANS[p][1]; g = []
    for e in (.05, .075, .10, .125, .15, .20, .25, .30, .40):
        for f in (.05, .075, .10, .125, .15, .20, .25):
            r = {"plan": p, "eval": e * m, "funded": f * m}
            for lv in LV:
                k = dict(ek=1, eusd=e * m, fk=1, fusd=f * m)
                x = S.go(p, L[lv], I[lv], S.policy(p, one_ticket=1, **k)); y = S.go(p, L[lv], I[lv][:, :252], S.policy(p, **k))
                r[lv] = (round(float(x[:, 0].mean())), round(float(y[:, 0].mean() / 12)), round(100 * float((x[:, 4] > 0).mean())), round(float(x[:, 1].mean() / S.PLANS[p][7]), 2))
            g.append(r)
    out["ticket"] += g
    for lv in LV:
        a, b = max(g, key=lambda r: r[lv][0]), max(g, key=lambda r: r[lv][1])
        print(p, lv, "best per eval bought: $%d/$%d EV %d paid %d%% (x%.1f)" % (a["eval"], a["funded"], *[a[lv][i] for i in (0, 2, 3)]), "| best per month: $%d/$%d = $%d (its EV per eval %d)" % (b["eval"], b["funded"], b[lv][1], b[lv][0]), flush=True)
json.dump(out["ticket"], open(os.path.join(S.HERE, "finer_grid.json"), "w"))
