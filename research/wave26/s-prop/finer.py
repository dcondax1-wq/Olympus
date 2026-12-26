"""(a) $ per eval bought (no hurry) against $ per month (one slot, always busy) for each flat size; (b) the ATLAS funded 25K, neighbours of $150.
Post hoc: finer steps around the registered grid, to see a plateau, not to pick a new size."""
import json, os
import numpy as np
import sim as S
t, s = S.load(); L, n = S.pools(t, s); L["Y26"] = (L["O"][0], 1.0, None)
LV = ["Z", "O", "M10", "M25", "Y26"]; N = 8000
out = {"ticket": [], "funded": []}
I = {k: S.paths(L[k], n, N=N, D=504) for k in LV}
N = 40000
for start, k0 in (("from $0", {}), ("from today", dict(b0=429, pk0=883, best0=676))):
    for nm, k in [("live", dict(live=True))] + [(f"live, skip over {x:.0%} of the room", dict(live=True, maxr=-x)) for x in (.2, .3)] + [(f"${u}", dict(fk=1, fusd=u)) for u in (75, 100, 125, 150, 175, 200, 250)] + [("$150, or 1 micro up to 30%", dict(fk=1, fusd=150, maxr=.3))]:
        r = {"start": start, "rule": nm}
        for lv in ("Z", "O", "H1", "H2", "M10", "M25"):
            x = S.go("B25", L[lv], S.paths(L[lv], n, N=N), S.policy("B25", start_funded=1, one_ticket=1, **k0, **k))
            fp = x[:, 4] > 0
            r[lv] = {"usd": round(float(x[:, 1].mean())), "paid": round(100 * float(fp.mean())), "days": int(np.median(x[fp, 4])), "lost_first": round(100 * float((x[:, 10] == 1).mean()))}
        out["funded"].append(r)
        print(start, f"{nm:22s}", *[f"{l} ${r[l]['usd']} paid {r[l]['paid']}% d{r[l]['days']} lost {r[l]['lost_first']}% |" for l in ("Z", "O", "H1", "H2", "M10", "M25")], flush=True)
json.dump(out, open(os.path.join(S.HERE, "finer.json"), "w"))
